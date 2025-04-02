import { useState, useEffect } from 'react';
import {
  Box,
  Paper,
  Typography,
  Button,
  Grid,
  CircularProgress,
  Alert,
  Stepper,
  Step,
  StepLabel,
  StepContent,
  Chip,
  List,
  ListItem,
  ListItemText,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  TextField,
  IconButton,
  Tooltip,
  FormControl,
  FormControlLabel,
  RadioGroup,
  Radio,
  FormLabel,
  Divider,
  Container,
  Avatar,
} from '@mui/material';
import { 
  CloudUpload as CloudUploadIcon,
  VerifiedUser as VerifiedUserIcon,
  Settings as SettingsIcon,
  Refresh as RefreshIcon,
  ThumbUp as ApproveIcon,
  ThumbDown as RejectIcon,
} from '@mui/icons-material';
import { websocketService } from '../services/websocket';
import { Step as VerificationStep, ValidationRequestData } from '../types/websocket';

export default function DocumentVerification() {
  const [files, setFiles] = useState<File[]>([]);
  const [uploadedFilenames, setUploadedFilenames] = useState<string[]>([]);
  const [isUploading, setIsUploading] = useState(false);
  const [isVerifying, setIsVerifying] = useState(false);
  const [status, setStatus] = useState<{
    type: 'success' | 'error' | 'info';
    message: string;
  } | null>(null);
  const [steps, setSteps] = useState<VerificationStep[]>([]);
  const [verificationOutput, setVerificationOutput] = useState<string | null>(null);
  const [isSettingsOpen, setIsSettingsOpen] = useState(false);
  const [storageDirectory, setStorageDirectory] = useState<string>('');
  const [newDirectory, setNewDirectory] = useState<string>('');
  const [storedDocuments, setStoredDocuments] = useState<any[]>([]);
  const [isDocumentsDialogOpen, setIsDocumentsDialogOpen] = useState(false);
  const [isDirectoryCreating, setIsDirectoryCreating] = useState(false);
  const [directoryStatus, setDirectoryStatus] = useState<any>(null);
  const [isRefreshing, setIsRefreshing] = useState(false);
  const [clientId, setClientId] = useState<string>('');
  const [validationRequest, setValidationRequest] = useState<ValidationRequestData | null>(null);
  const [validationDecision, setValidationDecision] = useState<'accept' | 'partial_reject' | 'complete_reject'>('accept');
  const [validationReason, setValidationReason] = useState<string>('');
  const [additionalInfo, setAdditionalInfo] = useState<string>('');
  const [verificationType, setVerificationType] = useState<'general' | 'medical' | 'both'>('both');
  const [isValidationDialogOpen, setIsValidationDialogOpen] = useState<boolean>(false);
  const [isSubmittingValidation, setIsSubmittingValidation] = useState(false);

  useEffect(() => {
    const unsubscribe = websocketService.subscribe((message) => {
      if (message.type === 'step_update') {
        setSteps(prevSteps => {
          const existingIndex = prevSteps.findIndex(s => s.description === message.data.description);
          if (existingIndex >= 0) {
            // Update existing step
            const newSteps = [...prevSteps];
            newSteps[existingIndex] = message.data;
            return newSteps;
          } else {
            // Add new step
            return [...prevSteps, message.data];
          }
        });
      } else if (message.type === 'stream_response') {
        if (message.data.status_code === 200) {
          setIsVerifying(false);
          setStatus({
            type: 'success',
            message: 'Verification completed successfully!',
          });
          setVerificationOutput(message.data.output);
        } else if (message.data.status_code === 500) {
          setIsVerifying(false);
          setStatus({
            type: 'error',
            message: 'Verification failed',
          });
          setVerificationOutput(message.data.output);
        }
      } else if (message.type === 'error') {
        setIsUploading(false);
        setIsVerifying(false);
        setStatus({
          type: 'error',
          message: message.data.message,
        });
      } else if (message.type === 'validation_request') {
        // Handle validation request from backend
        console.log('Received validation request:', message.data);
        setValidationRequest(message.data);
        
        // Extract client ID from websocketService
        if (websocketService.getClientId()) {
          setClientId(websocketService.getClientId() || '');
        }
        
        // Show validation dialog
        setIsValidationDialogOpen(true);
      }
    });

    // Fetch storage directory and documents on mount
    fetchStorageDirectory();
    fetchDocuments();

    return () => {
      unsubscribe();
    };
  }, []);

  const fetchStorageDirectory = async () => {
    try {
      const response = await fetch('/api/config/storage');
      
      // Check if response is OK
      if (!response.ok) {
        const contentType = response.headers.get('content-type');
        if (contentType && contentType.includes('text/html')) {
          console.error('Server returned HTML instead of JSON');
          setStatus({
            type: 'error',
            message: 'Server error: API endpoint returned HTML instead of JSON. Check your server configuration.'
          });
          return;
        }
        throw new Error(`Server responded with status: ${response.status}`);
      }
      
      const text = await response.text();
      let data;
      try {
        data = JSON.parse(text);
      } catch (e) {
        console.error('Failed to parse JSON response:', text.substring(0, 100));
        setStatus({
          type: 'error',
          message: 'Failed to parse server response as JSON. Check your API server.'
        });
        return;
      }
      
      setStorageDirectory(data.directory);
    } catch (error) {
      console.error('Failed to fetch storage directory:', error);
      setStatus({
        type: 'error',
        message: error instanceof Error ? error.message : 'Failed to fetch storage directory'
      });
    }
  };

  const fetchDocuments = async () => {
    try {
      const response = await fetch('/api/documents');
      
      // Check if response is OK
      if (!response.ok) {
        const contentType = response.headers.get('content-type');
        if (contentType && contentType.includes('text/html')) {
          console.error('Server returned HTML instead of JSON');
          setStatus({
            type: 'error',
            message: 'Server error: API endpoint returned HTML instead of JSON. Check your server configuration.'
          });
          return;
        }
        throw new Error(`Server responded with status: ${response.status}`);
      }
      
      const text = await response.text();
      let data;
      try {
        data = JSON.parse(text);
      } catch (e) {
        console.error('Failed to parse JSON response:', text.substring(0, 100));
        setStatus({
          type: 'error',
          message: 'Failed to parse server response as JSON. Check your API server.'
        });
        return;
      }
      
      setStoredDocuments(data.documents || []);
    } catch (error) {
      console.error('Failed to fetch documents:', error);
      setStatus({
        type: 'error',
        message: error instanceof Error ? error.message : 'Failed to fetch documents'
      });
    }
  };

  const updateStorageDirectory = async () => {
    try {
      const response = await fetch('/api/config/storage', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ directory: storageDirectory }),
      });
      
      // Check if response is OK
      if (!response.ok) {
        const contentType = response.headers.get('content-type');
        if (contentType && contentType.includes('text/html')) {
          console.error('Server returned HTML instead of JSON');
          setStatus({
            type: 'error',
            message: 'Server error: API endpoint returned HTML instead of JSON. Check your server configuration.'
          });
          return;
        }
        throw new Error(`Server responded with status: ${response.status}`);
      }
      
      const text = await response.text();
      let data;
      try {
        data = JSON.parse(text);
      } catch (e) {
        console.error('Failed to parse JSON response:', text.substring(0, 100));
        setStatus({
          type: 'error',
          message: 'Failed to parse server response as JSON. Check your API server.'
        });
        return;
      }
      
      if (data.error) {
        setStatus({
          type: 'error',
          message: data.error,
        });
      } else {
        setStatus({
          type: 'success',
          message: data.message,
        });
        // Close dialog
        setIsSettingsOpen(false);
        // Refresh documents list
        fetchDocuments();
      }
    } catch (error) {
      console.error('Failed to update storage directory:', error);
      setStatus({
        type: 'error',
        message: error instanceof Error ? error.message : 'Failed to update storage directory',
      });
    }
  };

  const createNewDirectory = async () => {
    if (!newDirectory) {
      setStatus({
        type: 'error',
        message: 'Please enter a directory name',
      });
      return;
    }

    setIsDirectoryCreating(true);
    try {
      const response = await fetch('/api/config/storage', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ directory: newDirectory }),
      });
      
      // Check if response is OK
      if (!response.ok) {
        const contentType = response.headers.get('content-type');
        if (contentType && contentType.includes('text/html')) {
          console.error('Server returned HTML instead of JSON');
          setStatus({
            type: 'error',
            message: 'Server error: API endpoint returned HTML instead of JSON. Check your server configuration.'
          });
          return;
        }
        throw new Error(`Server responded with status: ${response.status}`);
      }
      
      const text = await response.text();
      let data;
      try {
        data = JSON.parse(text);
      } catch (e) {
        console.error('Failed to parse JSON response:', text.substring(0, 100));
        setStatus({
          type: 'error',
          message: 'Failed to parse server response as JSON. Check your API server.'
        });
        return;
      }
      
      if (data.error) {
        setStatus({
          type: 'error',
          message: data.error,
        });
      } else {
        setStatus({
          type: 'success',
          message: data.message,
        });
        // Update the current directory
        setStorageDirectory(data.directory);
        // Clear new directory field
        setNewDirectory('');
        // Refresh documents list
        fetchDocuments();
      }
    } catch (error) {
      console.error('Failed to create new directory:', error);
      setStatus({
        type: 'error',
        message: error instanceof Error ? error.message : 'Failed to create new directory',
      });
    } finally {
      setIsDirectoryCreating(false);
    }
  };

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files) {
      // Convert FileList to array and append to existing files
      const newFiles = Array.from(e.target.files);
      setFiles(prev => [...prev, ...newFiles]);
      setStatus(null);
    }
  };

  const removeFile = (index: number) => {
    setFiles(prev => prev.filter((_, i) => i !== index));
  };

  const handleUpload = async () => {
    if (files.length === 0) return;

    setIsUploading(true);
    setStatus(null);
    setUploadedFilenames([]);

    try {
      // Upload files one by one using WebSocket
      const filenames = await websocketService.uploadMultipleDocuments(files);
      setUploadedFilenames(filenames);
      setStatus({
        type: 'success',
        message: `${filenames.length} document(s) uploaded successfully!`,
      });
      // Refresh documents list
      fetchDocuments();
    } catch (error) {
      setStatus({
        type: 'error',
        message: error instanceof Error ? error.message : 'Upload failed',
      });
    } finally {
      setIsUploading(false);
    }
  };

  const handleVerify = () => {
    if (uploadedFilenames.length === 0) return;

    setIsVerifying(true);
    setStatus(null);
    setSteps([]);
    setVerificationOutput(null);

    try {
      // If multiple files, pass array, otherwise pass single string
      const filenamesToVerify = uploadedFilenames.length > 1
        ? uploadedFilenames
        : uploadedFilenames[0];
        
      websocketService.verifyDocument(filenamesToVerify);
      setStatus({
        type: 'info',
        message: 'Verification process started...',
      });
    } catch (error) {
      setIsVerifying(false);
      setStatus({
        type: 'error',
        message: error instanceof Error ? error.message : 'Verification failed to start',
      });
    }
  };

  const handleSelectExistingDocument = (filename: string) => {
    if (!uploadedFilenames.includes(filename)) {
      setUploadedFilenames(prev => [...prev, filename]);
    }
    setIsDocumentsDialogOpen(false);
  };

  const getStepColor = (status: VerificationStep['status']) => {
    switch (status) {
      case 'completed':
        return 'success';
      case 'in_progress':
        return 'primary';
      case 'failed':
        return 'error';
      default:
        return 'default';
    }
  };

  const checkDirectoryStatus = async () => {
    setIsRefreshing(true);
    try {
      const response = await fetch('/api/config/storage/status');
      
      // Check if response is OK
      if (!response.ok) {
        const contentType = response.headers.get('content-type');
        if (contentType && contentType.includes('text/html')) {
          console.error('Server returned HTML instead of JSON');
          setStatus({
            type: 'error',
            message: 'Server error: API endpoint returned HTML instead of JSON. Check your server configuration.'
          });
          return;
        }
        throw new Error(`Server responded with status: ${response.status}`);
      }
      
      const text = await response.text();
      let data;
      try {
        data = JSON.parse(text);
      } catch (e) {
        console.error('Failed to parse JSON response:', text.substring(0, 100));
        setStatus({
          type: 'error',
          message: 'Failed to parse server response as JSON. Check your API server.'
        });
        return;
      }
      
      setDirectoryStatus(data);
      console.log('Directory status:', data);
      
      // If there was an error, show it
      if (data.error) {
        setStatus({
          type: 'error',
          message: data.error
        });
      }
      
      // Refresh documents too
      fetchDocuments();
    } catch (error) {
      console.error('Failed to fetch directory status:', error);
      setStatus({
        type: 'error',
        message: error instanceof Error ? error.message : 'Failed to check directory status'
      });
    } finally {
      setIsRefreshing(false);
    }
  };

  // Call this on initial load
  useEffect(() => {
    checkDirectoryStatus();
  }, []);

  const handleValidationSubmit = async () => {
    // Validate required fields
    if (validationDecision === 'partial_reject') {
      if (!validationReason.trim()) {
        setStatus({
          type: 'error',
          message: 'Please provide a reason for partial rejection'
        });
        return;
      }
      
      if (!additionalInfo.trim()) {
        setStatus({
          type: 'error',
          message: 'Please specify additional information needed'
        });
        return;
      }
    } else if (validationDecision === 'complete_reject' && !validationReason.trim()) {
      setStatus({
        type: 'error',
        message: 'Please provide a reason for complete rejection'
      });
      return;
    }

    if (!clientId) {
      console.error('No client ID available');
      setStatus({
        type: 'error',
        message: 'No client ID available. Cannot submit validation.'
      });
      return;
    }

    // Create the validation result payload
    const validationResult = {
      client_id: clientId,
      decision: validationDecision,
      reason: validationReason,
      additional_info_needed: additionalInfo ? additionalInfo.split(',').map(item => item.trim()) : [],
      verification_type: validationDecision === 'partial_reject' ? verificationType : undefined
    };

    try {
      // Set loading state
      setIsSubmittingValidation(true);
      
      // Send the result to the backend
      const response = await fetch('/api/validation/result', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(validationResult),
      });
      
      // Process response
      if (!response.ok) {
        const contentType = response.headers.get('content-type');
        if (contentType && contentType.includes('text/html')) {
          throw new Error('Server returned HTML instead of JSON. The API endpoint may not be working correctly.');
        }
        throw new Error(`Server responded with status: ${response.status}`);
      }
      
      const text = await response.text();
      let data;
      try {
        data = JSON.parse(text);
      } catch (e) {
        console.error('Failed to parse JSON response:', text.substring(0, 100));
        throw new Error('Failed to parse server response as JSON');
      }
      
      if (data.error) {
        throw new Error(data.error);
      } else {
        setStatus({
          type: 'success',
          message: data.message || 'Validation result sent successfully',
        });
        
        // Only close the dialog after successful submission
        setIsValidationDialogOpen(false);
        setValidationRequest(null);
        
        // Reset validation form
        setValidationDecision('accept');
        setValidationReason('');
        setAdditionalInfo('');
        setVerificationType('both');
      }
    } catch (error) {
      console.error('Failed to send validation result:', error);
      setStatus({
        type: 'error',
        message: error instanceof Error ? error.message : 'Failed to send validation result',
      });
    } finally {
      setIsSubmittingValidation(false);
    }
  };

  return (
    <Box 
      sx={{ 
        width: '100vw',
        minHeight: '100vh',
        display: 'flex',
        justifyContent: 'center',
        alignItems: 'center',
        background: 'linear-gradient(135deg, #f8fafd 0%, #e4ebf5 100%)'
      }}
    >
      <Box 
        sx={{
          width: '100%',
          maxWidth: '1000px',
          mx: 'auto',
          p: { xs: 2, sm: 3, md: 4 },
        }}
      >
        <Paper 
          elevation={3} 
          sx={{ 
            p: { xs: 2, sm: 3 }, 
            mb: 4, 
            borderRadius: 2,
            background: 'linear-gradient(135deg, #233876 0%, #0c184d 100%)',
            color: 'white',
            textAlign: 'center',
            overflow: 'hidden',
            position: 'relative'
          }}
        >
          <Box 
            sx={{ 
              position: 'absolute', 
              top: -20, 
              right: -20, 
              width: 150, 
              height: 150, 
              borderRadius: '50%', 
              background: 'rgba(255,255,255,0.05)' 
            }} 
          />
          <Box 
            sx={{ 
              position: 'absolute', 
              bottom: -30, 
              left: -30, 
              width: 180, 
              height: 180, 
              borderRadius: '50%', 
              background: 'rgba(255,255,255,0.07)' 
            }} 
          />
          <Typography variant="h4" gutterBottom fontWeight="700" sx={{ position: 'relative', zIndex: 1 }}>
        Athlete Document Verification
      </Typography>
          <Typography variant="body1" sx={{ position: 'relative', zIndex: 1 }}>
            Secure document processing and verification system for athlete certifications
          </Typography>
        </Paper>

        <Grid container spacing={3} sx={{ display: 'flex', justifyContent: 'center' }}>
          <Grid item xs={12} md={8}>
            <Paper 
              elevation={2} 
              sx={{ 
                p: { xs: 2, sm: 3 }, 
                height: '100%', 
                borderRadius: 2,
                boxShadow: '0 4px 20px rgba(0,0,0,0.05)',
                border: '1px solid rgba(0, 0, 0, 0.05)'
              }}
            >
              <Box sx={{ 
                display: 'flex', 
                alignItems: 'center', 
                justifyContent: 'space-between',
                mb: 3, 
                pb: 2,
                borderBottom: '1px solid rgba(0, 0, 0, 0.08)'
              }}>
                <Box sx={{ display: 'flex', alignItems: 'center' }}>
                  <Avatar sx={{ 
                    bgcolor: 'primary.light', 
                    color: 'primary.main', 
                    mr: 1.5,
                    width: 40,
                    height: 40
                  }}>
                    <CloudUploadIcon sx={{ fontSize: 22 }} />
                  </Avatar>
                  <Typography variant="h6" fontWeight="600">
                    Upload Documents
                  </Typography>
                </Box>
                <Box sx={{ display: 'flex', alignItems: 'center' }}>
                  <Typography variant="body2" color="text.secondary" sx={{ mr: 1 }}>
                    {directoryStatus?.document_count || 0} document(s)
                  </Typography>
                  <Tooltip title="Refresh document count">
                    <IconButton 
                      size="small" 
                      onClick={checkDirectoryStatus}
                      disabled={isRefreshing}
                      sx={{ mr: 1 }}
                    >
                      {isRefreshing ? (
                        <CircularProgress size={18} />
                      ) : (
                        <RefreshIcon fontSize="small" />
                      )}
                    </IconButton>
                  </Tooltip>
                  <Tooltip title="Storage settings">
                    <IconButton 
                      size="small"
                      onClick={() => setIsSettingsOpen(true)}
                    >
                      <SettingsIcon fontSize="small" />
                    </IconButton>
                  </Tooltip>
                </Box>
              </Box>
              
              <Box 
                sx={{ 
                  p: 3, 
                  border: '2px dashed rgba(25, 118, 210, 0.3)',
                  borderRadius: 2,
                  display: 'flex',
                  flexDirection: 'column',
                  alignItems: 'center',
                  justifyContent: 'center',
                  bgcolor: 'rgba(25, 118, 210, 0.03)',
                  transition: 'all 0.2s ease',
                  '&:hover': {
                    borderColor: 'primary.main',
                    bgcolor: 'rgba(25, 118, 210, 0.05)'
                  }
                }}
              >
                <CloudUploadIcon sx={{ fontSize: 40, color: 'primary.main', mb: 2, opacity: 0.7 }} />
                <Typography variant="subtitle1" fontWeight="medium" color="primary" gutterBottom>
                  Drag & Drop or Click to Upload
                </Typography>
                <Typography variant="body2" color="text.secondary" align="center" sx={{ mb: 2 }}>
                  Supported formats: PDF, JPEG, PNG
        </Typography>
            <Button
                  variant="contained"
              component="label"
              disabled={isUploading || isVerifying}
                  sx={{ 
                    borderRadius: 28,
                    px: 3,
                    py: 1,
                    boxShadow: '0 4px 10px rgba(25, 118, 210, 0.2)'
                  }}
                >
                  Browse Files
              <input
                type="file"
                hidden
                onChange={handleFileChange}
                accept=".pdf,.jpg,.jpeg,.png"
                disabled={isUploading || isVerifying}
                    multiple
              />
            </Button>
              </Box>

              {files.length > 0 && (
                <Box sx={{ mt: 3, p: 2, bgcolor: 'rgba(0, 0, 0, 0.02)', borderRadius: 2 }}>
                  <Typography variant="subtitle2" sx={{ mb: 1.5, fontWeight: 600 }}>Selected files:</Typography>
                  <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 1 }}>
                    {files.map((file, index) => (
                      <Chip
                        key={index}
                        label={file.name}
                        onDelete={() => removeFile(index)}
                        disabled={isUploading}
                        sx={{
                          bgcolor: 'background.paper',
                          boxShadow: '0 1px 3px rgba(0,0,0,0.08)',
                          '&:hover': {
                            bgcolor: 'background.paper'
                          }
                        }}
                      />
                    ))}
                  </Box>
                  <Box sx={{ mt: 2, display: 'flex', justifyContent: 'flex-end' }}>
            <Button
              variant="contained"
              color="primary"
              onClick={handleUpload}
                      disabled={files.length === 0 || isUploading || isVerifying}
                      sx={{ borderRadius: 28, px: 3, boxShadow: '0 4px 10px rgba(25, 118, 210, 0.2)' }}
            >
              {isUploading ? (
                <>
                          <CircularProgress size={20} sx={{ mr: 1 }} color="inherit" />
                  Uploading...
                </>
              ) : (
                        'Upload Files'
                      )}
                    </Button>
                  </Box>
                </Box>
              )}

              <Box sx={{ mt: 3, display: 'flex', justifyContent: 'center' }}>
                <Button
                  variant="text"
                  onClick={() => setIsDocumentsDialogOpen(true)}
                  disabled={isUploading || isVerifying}
                  sx={{ textTransform: 'none' }}
                >
                  Or select from existing documents
            </Button>
              </Box>
            </Paper>
        </Grid>

          <Grid item xs={12} md={4}>
            <Paper 
              elevation={2} 
              sx={{ 
                p: { xs: 2, sm: 3 }, 
                height: '100%', 
                borderRadius: 2,
                boxShadow: '0 4px 20px rgba(0,0,0,0.05)',
                border: '1px solid rgba(0, 0, 0, 0.05)',
                display: 'flex',
                flexDirection: 'column'
              }}
            >
              <Box sx={{ 
                display: 'flex', 
                alignItems: 'center', 
                mb: 3, 
                pb: 2,
                borderBottom: '1px solid rgba(0, 0, 0, 0.08)'
              }}>
                <Avatar sx={{ 
                  bgcolor: 'secondary.light', 
                  color: 'secondary.main', 
                  mr: 1.5,
                  width: 40,
                  height: 40
                }}>
                  <VerifiedUserIcon sx={{ fontSize: 22 }} />
                </Avatar>
                <Typography variant="h6" fontWeight="600">
                  Verification
            </Typography>
              </Box>

              {uploadedFilenames.length > 0 ? (
                <>
                  <Typography variant="subtitle2" sx={{ mb: 1.5, fontWeight: 600 }}>Documents ready to verify:</Typography>
                  <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 1, mb: 2 }}>
                    {uploadedFilenames.map((filename, index) => (
                      <Chip
                        key={index}
                        label={filename}
                        onDelete={() => {
                          setUploadedFilenames(prev => 
                            prev.filter((_, i) => i !== index)
                          );
                        }}
                        disabled={isVerifying}
                        sx={{
                          bgcolor: 'background.paper',
                          boxShadow: '0 1px 3px rgba(0,0,0,0.08)',
                          '&:hover': {
                            bgcolor: 'background.paper'
                          }
                        }}
                      />
                    ))}
                  </Box>
                  <Box sx={{ mt: 'auto', pt: 2 }}>
            <Button
              variant="contained"
              color="secondary"
              startIcon={<VerifiedUserIcon />}
              onClick={handleVerify}
                      disabled={uploadedFilenames.length === 0 || isVerifying}
              fullWidth
                      sx={{ 
                        borderRadius: 28, 
                        py: 1,
                        boxShadow: '0 4px 10px rgba(156, 39, 176, 0.2)'
                      }}
            >
              {isVerifying ? (
                <>
                          <CircularProgress size={20} sx={{ mr: 1 }} color="inherit" />
                  Verifying...
                        </>
                      ) : (
                        'Verify Documents'
                      )}
                    </Button>
                  </Box>
                </>
              ) : (
                <Box sx={{ 
                  display: 'flex', 
                  flexDirection: 'column', 
                  alignItems: 'center', 
                  justifyContent: 'center',
                  height: '100%',
                  py: 4,
                  bgcolor: 'rgba(0, 0, 0, 0.02)',
                  borderRadius: 1
                }}>
                  <VerifiedUserIcon sx={{ color: 'text.disabled', fontSize: 48, mb: 2 }} />
                  <Typography variant="body2" color="text.secondary" align="center">
                    Upload documents first to start the verification process
                  </Typography>
                </Box>
              )}
            </Paper>
          </Grid>
        </Grid>

        {status && (
          <Alert 
            severity={status.type} 
            sx={{ 
              mt: 3,
              mb: 3,
              borderRadius: 2,
              boxShadow: '0 2px 8px rgba(0,0,0,0.1)'
            }}
          >
            {status.message}
          </Alert>
        )}

        {steps.length > 0 && (
          <Paper 
            elevation={2} 
            sx={{ 
              p: { xs: 2, sm: 3 }, 
              mb: 3,
              borderRadius: 2,
              boxShadow: '0 4px 20px rgba(0,0,0,0.05)',
              border: '1px solid rgba(0, 0, 0, 0.05)'
            }}
          >
            <Box sx={{ 
              display: 'flex', 
              alignItems: 'center', 
              mb: 3, 
              pb: 2,
              borderBottom: '1px solid rgba(0, 0, 0, 0.08)'
            }}>
              <Typography variant="h6" fontWeight="600">
              Verification Progress
            </Typography>
            </Box>
            <Stepper orientation="vertical" sx={{ mt: 2 }}>
              {steps.map((step, index) => (
                <Step key={index} active={step.status === 'in_progress'} completed={step.status === 'completed'}>
                  <StepLabel
                    error={step.status === 'failed'}
                    StepIconProps={{
                      sx: { color: getStepColor(step.status) }
                    }}
                  >
                    <Typography fontWeight={step.status === 'in_progress' ? 600 : 400}>
                        {step.description}
                      </Typography>
                  </StepLabel>
                  <StepContent>
                    <Typography color="text.secondary" variant="body2">
                      {step.details || 'In progress...'}
                      </Typography>
                  </StepContent>
                </Step>
              ))}
            </Stepper>
          </Paper>
        )}

        {verificationOutput && (
          <Paper 
            elevation={2} 
            sx={{ 
              p: { xs: 2, sm: 3 },
              borderRadius: 2,
              boxShadow: '0 4px 20px rgba(0,0,0,0.05)',
              border: '1px solid rgba(0, 0, 0, 0.05)'
            }}
          >
            <Box sx={{ 
              display: 'flex', 
              alignItems: 'center', 
              mb: 3, 
              pb: 2,
              borderBottom: '1px solid rgba(0, 0, 0, 0.08)'
            }}>
              <Typography variant="h6" fontWeight="600">
                Verification Result
              </Typography>
            </Box>
            
            {/* Parse and format the verification output if it's valid JSON */}
            {(() => {
              try {
                const parsedOutput = typeof verificationOutput === 'string' ? 
                  JSON.parse(verificationOutput) : verificationOutput;
                
                return (
                  <Box>
                    {Object.entries(parsedOutput).map(([section, content]) => (
                      <Paper 
                        key={section}
                        variant="outlined" 
                        sx={{ 
                          p: 2, 
                          mb: 2,
                          bgcolor: 'rgba(0, 0, 0, 0.01)', 
                          borderRadius: 1,
                          borderColor: 'rgba(0, 0, 0, 0.08)',
                          overflow: 'hidden'
                        }}
                      >
                        <Typography 
                          variant="subtitle1" 
                          fontWeight="600" 
                          color="primary.dark"
                          sx={{ mb: 1 }}
                        >
                          {section.replace(/_/g, ' ').split(' ').map(word => word.charAt(0).toUpperCase() + word.slice(1)).join(' ')}
                        </Typography>

                        <Box sx={{ pl: 1 }}>
                          {typeof content === 'object' ? (
                            Object.entries(content).map(([key, value]) => (
                              <Box key={key} sx={{ mb: 1.5 }}>
                                <Typography variant="subtitle2" color="text.secondary" sx={{ fontWeight: 500, mb: 0.5 }}>
                                  {key.replace(/_/g, ' ').split(' ').map(word => word.charAt(0).toUpperCase() + word.slice(1)).join(' ')}:
                                </Typography>
                                <Paper 
                                  elevation={0} 
                                  sx={{ 
                                    p: 1.5, 
                                    bgcolor: key.includes('valid') && value === true ? 'success.50' : 
                                            key.includes('valid') && value === false ? 'error.50' : 
                                            'rgba(0,0,0,0.02)', 
                                    borderRadius: 1,
                                    border: '1px solid rgba(0,0,0,0.05)'
                                  }}
                                >
                                  <Typography 
                                    variant="body2" 
                                    sx={{ 
                                      color: key.includes('valid') && value === true ? 'success.dark' : 
                                            key.includes('valid') && value === false ? 'error.dark' : 
                                            'text.primary',
                                      whiteSpace: 'pre-wrap'
                                    }}
                                  >
                                    {typeof value === 'boolean' ? 
                                      (value ? 'Yes' : 'No') : 
                                      typeof value === 'object' ? 
                                        JSON.stringify(value, null, 2) : 
                                        String(value)
                                    }
                                  </Typography>
                                </Paper>
                              </Box>
                            ))
                          ) : (
                            <Typography variant="body2">{String(content)}</Typography>
                          )}
                        </Box>
                      </Paper>
                    ))}
                  </Box>
                );
              } catch (e) {
                // If it's not valid JSON, or any error occurs, display as pre-formatted text
                return (
                  <Paper 
                    variant="outlined" 
                    sx={{ 
                      p: 2, 
                      bgcolor: 'rgba(0, 0, 0, 0.02)', 
                      borderRadius: 1,
                      borderColor: 'rgba(0, 0, 0, 0.08)'
                    }}
                  >
                    <Typography variant="body2" component="pre" sx={{ whiteSpace: 'pre-wrap' }}>
                      {verificationOutput}
                    </Typography>
                  </Paper>
                );
              }
            })()}
          </Paper>
        )}

        {/* Settings Dialog */}
        <Dialog 
          open={isSettingsOpen} 
          onClose={() => setIsSettingsOpen(false)}
          PaperProps={{
            sx: {
              borderRadius: 2,
              boxShadow: '0 8px 24px rgba(0,0,0,0.15)'
            }
          }}
        >
          <DialogTitle sx={{ borderBottom: '1px solid rgba(0, 0, 0, 0.1)', fontWeight: 600 }}>
            Storage Settings
          </DialogTitle>
          <DialogContent sx={{ mt: 2 }}>
            <TextField
              label="Document Storage Directory"
              fullWidth
              margin="normal"
              value={storageDirectory}
              onChange={(e) => setStorageDirectory(e.target.value)}
              helperText="Specify where documents should be stored on the server"
              variant="outlined"
            />
            <TextField
              label="New Directory"
              fullWidth
              margin="normal"
              value={newDirectory}
              onChange={(e) => setNewDirectory(e.target.value)}
              helperText="Enter a new directory name"
              variant="outlined"
            />
          </DialogContent>
          <DialogActions sx={{ px: 3, pb: 3 }}>
            <Button 
              onClick={() => setIsSettingsOpen(false)}
              variant="outlined"
              sx={{ borderRadius: 28 }}
            >
              Cancel
            </Button>
            <Button 
              onClick={updateStorageDirectory} 
              variant="contained"
              sx={{ borderRadius: 28 }}
            >
              Save
            </Button>
            <Button 
              onClick={createNewDirectory} 
              variant="contained"
              color="success"
              disabled={!newDirectory || isDirectoryCreating}
              startIcon={isDirectoryCreating ? <CircularProgress size={20} /> : null}
              sx={{ borderRadius: 28 }}
            >
              {isDirectoryCreating ? 'Creating...' : 'Create New Directory'}
            </Button>
          </DialogActions>
        </Dialog>

        {/* Document Selection Dialog */}
        <Dialog 
          open={isDocumentsDialogOpen} 
          onClose={() => setIsDocumentsDialogOpen(false)}
          maxWidth="md"
          fullWidth
          PaperProps={{
            sx: {
              borderRadius: 2,
              boxShadow: '0 8px 24px rgba(0,0,0,0.15)'
            }
          }}
        >
          <DialogTitle sx={{ borderBottom: '1px solid rgba(0, 0, 0, 0.1)', fontWeight: 600 }}>
            Select Existing Documents
          </DialogTitle>
          <DialogContent sx={{ mt: 2 }}>
            {storedDocuments.length === 0 ? (
              <Box sx={{ 
                display: 'flex', 
                flexDirection: 'column', 
                alignItems: 'center', 
                justifyContent: 'center',
                py: 6
              }}>
                <Typography color="text.secondary" variant="body1">
                  No documents found in storage
                </Typography>
              </Box>
            ) : (
              <Paper variant="outlined" sx={{ borderRadius: 1 }}>
                <List sx={{ maxHeight: '60vh', overflow: 'auto' }}>
                  {storedDocuments.map((doc, index) => (
                    <ListItem 
                      key={index} 
                      onClick={() => handleSelectExistingDocument(doc.filename)}
                      selected={uploadedFilenames.includes(doc.filename)}
                      sx={{
                        borderBottom: index < storedDocuments.length - 1 ? '1px solid rgba(0, 0, 0, 0.05)' : 'none',
                        cursor: 'pointer',
                        '&:hover': {
                          bgcolor: 'rgba(0, 0, 0, 0.03)'
                        }
                      }}
                    >
                      <ListItemText 
                        primary={doc.filename} 
                        secondary={`Last modified: ${new Date(doc.last_modified).toLocaleString()}`} 
                      />
                    </ListItem>
                  ))}
                </List>
              </Paper>
            )}
          </DialogContent>
          <DialogActions sx={{ px: 3, pb: 3 }}>
            <Button 
              onClick={() => setIsDocumentsDialogOpen(false)}
              variant="contained"
              sx={{ borderRadius: 28 }}
            >
              Close
            </Button>
          </DialogActions>
        </Dialog>

        {/* Validation Dialog */}
        <Dialog 
          open={isValidationDialogOpen && validationRequest !== null} 
          onClose={() => {}} 
          maxWidth="md"
          fullWidth
          disableEscapeKeyDown
          PaperProps={{
            sx: {
              borderRadius: 2,
              boxShadow: '0 8px 24px rgba(0,0,0,0.15)'
            }
          }}
        >
          <DialogTitle sx={{ 
            borderBottom: '1px solid rgba(0, 0, 0, 0.1)', 
            fontWeight: 500,
            bgcolor: 'primary.main',
            color: 'white'
          }}>
            Human Validation Required
          </DialogTitle>
          <DialogContent sx={{ mt: 2 }}>
            {status && status.type === 'error' && (
              <Alert severity="error" sx={{ mb: 2, borderRadius: 1 }}>
                {status.message}
              </Alert>
            )}
            
            {validationRequest && (
              <>
                <Alert severity="info" sx={{ mb: 3, borderRadius: 1 }}>
                  Please review the verification results and decide whether to approve, request additional information, or reject.
                </Alert>
                
                <Box sx={{ mb: 4 }}>
                  <Paper sx={{ p: 2, mb: 3, bgcolor: 'primary.50', borderRadius: 1 }}>
                    <Typography variant="h6" gutterBottom fontWeight={500}>
                      General Information
                    </Typography>
                    <Paper variant="outlined" sx={{ p: 2, bgcolor: 'background.paper', borderRadius: 1 }}>
                      {validationRequest.general_info && (
                        <Box>
                          {Object.entries(validationRequest.general_info).map(([key, value]) => (
                            <Box key={key} sx={{ mb: 1.5 }}>
                              <Typography variant="subtitle2" color="primary.dark" sx={{ fontWeight: 600, mb: 0.5 }}>
                                {key.replace(/_/g, ' ').split(' ').map(word => word.charAt(0).toUpperCase() + word.slice(1)).join(' ')}
                              </Typography>
                              <Paper 
                                elevation={0} 
                                sx={{ 
                                  p: 1.5, 
                                  bgcolor: 'rgba(0,0,0,0.02)', 
                                  borderRadius: 1,
                                  border: '1px solid rgba(0,0,0,0.05)'
                                }}
                              >
                                <Typography variant="body2">
                                  {typeof value === 'object' ? JSON.stringify(value, null, 2) : String(value)}
                                </Typography>
                              </Paper>
                            </Box>
                          ))}
                        </Box>
                      )}
                    </Paper>
                  </Paper>
                  
                  <Paper sx={{ p: 2, mb: 3, bgcolor: 'primary.50', borderRadius: 1 }}>
                    <Typography variant="h6" gutterBottom fontWeight={500}>
                      General Verification Results
                    </Typography>
                    <Paper variant="outlined" sx={{ p: 2, bgcolor: 'background.paper', borderRadius: 1 }}>
                      {validationRequest.general_verification && (
                        <Box>
                          {Object.entries(validationRequest.general_verification).map(([key, value]) => (
                            <Box key={key} sx={{ mb: 1.5 }}>
                              <Typography variant="subtitle2" color="primary.dark" sx={{ fontWeight: 600, mb: 0.5 }}>
                                {key.replace(/_/g, ' ').split(' ').map(word => word.charAt(0).toUpperCase() + word.slice(1)).join(' ')}
                              </Typography>
                              <Paper 
                                elevation={0} 
                                sx={{ 
                                  p: 1.5, 
                                  bgcolor: key.includes('pass') && value === true ? 'success.50' : 
                                          key.includes('pass') && value === false ? 'error.50' : 
                                          'rgba(0,0,0,0.02)', 
                                  borderRadius: 1,
                                  border: '1px solid rgba(0,0,0,0.05)'
                                }}
                              >
                                <Typography 
                                  variant="body2" 
                                  sx={{ 
                                    color: key.includes('pass') && value === true ? 'success.dark' : 
                                           key.includes('pass') && value === false ? 'error.dark' : 
                                           'text.primary'
                                  }}
                                >
                                  {typeof value === 'boolean' ? 
                                    (value ? 'Yes' : 'No') : 
                                    typeof value === 'object' ? 
                                      JSON.stringify(value, null, 2) : 
                                      String(value)
                                  }
                                </Typography>
                              </Paper>
                            </Box>
                          ))}
                        </Box>
                      )}
                    </Paper>
                  </Paper>
                  
                  <Divider sx={{ my: 3 }} />
                  
                  <Paper sx={{ p: 2, mb: 3, bgcolor: 'secondary.50', borderRadius: 1 }}>
                    <Typography variant="h6" gutterBottom fontWeight={500}>
                      Medical Information
                    </Typography>
                    <Paper variant="outlined" sx={{ p: 2, bgcolor: 'background.paper', borderRadius: 1 }}>
                      {validationRequest.medical_info && (
                        <Box>
                          {Object.entries(validationRequest.medical_info).map(([key, value]) => (
                            <Box key={key} sx={{ mb: 1.5 }}>
                              <Typography variant="subtitle2" color="secondary.dark" sx={{ fontWeight: 600, mb: 0.5 }}>
                                {key.replace(/_/g, ' ').split(' ').map(word => word.charAt(0).toUpperCase() + word.slice(1)).join(' ')}
                              </Typography>
                              <Paper 
                                elevation={0} 
                                sx={{ 
                                  p: 1.5, 
                                  bgcolor: 'rgba(0,0,0,0.02)', 
                                  borderRadius: 1,
                                  border: '1px solid rgba(0,0,0,0.05)'
                                }}
                              >
                                <Typography variant="body2">
                                  {typeof value === 'object' ? JSON.stringify(value, null, 2) : String(value)}
                                </Typography>
                              </Paper>
                            </Box>
                          ))}
                        </Box>
                      )}
                    </Paper>
                  </Paper>
                  
                  <Paper sx={{ p: 2, bgcolor: 'secondary.50', borderRadius: 1 }}>
                    <Typography variant="h6" gutterBottom fontWeight={500}>
                      Medical Verification Results
                    </Typography>
                    <Paper variant="outlined" sx={{ p: 2, bgcolor: 'background.paper', borderRadius: 1 }}>
                      {validationRequest.medical_verification && (
                        <Box>
                          {Object.entries(validationRequest.medical_verification).map(([key, value]) => (
                            <Box key={key} sx={{ mb: 1.5 }}>
                              <Typography variant="subtitle2" color="secondary.dark" sx={{ fontWeight: 600, mb: 0.5 }}>
                                {key.replace(/_/g, ' ').split(' ').map(word => word.charAt(0).toUpperCase() + word.slice(1)).join(' ')}
                              </Typography>
                              <Paper 
                                elevation={0} 
                                sx={{ 
                                  p: 1.5, 
                                  bgcolor: key.includes('pass') && value === true ? 'success.50' : 
                                          key.includes('pass') && value === false ? 'error.50' : 
                                          'rgba(0,0,0,0.02)', 
                                  borderRadius: 1,
                                  border: '1px solid rgba(0,0,0,0.05)'
                                }}
                              >
                                <Typography 
                                  variant="body2" 
                                  sx={{ 
                                    color: key.includes('pass') && value === true ? 'success.dark' : 
                                           key.includes('pass') && value === false ? 'error.dark' : 
                                           'text.primary'
                                  }}
                                >
                                  {typeof value === 'boolean' ? 
                                    (value ? 'Yes' : 'No') : 
                                    typeof value === 'object' ? 
                                      JSON.stringify(value, null, 2) : 
                                      String(value)
                                  }
                                </Typography>
                              </Paper>
                            </Box>
                          ))}
                        </Box>
                      )}
                    </Paper>
                  </Paper>
                </Box>
                
                <Divider sx={{ my: 3 }} />
                
                <Paper sx={{ p: 3, bgcolor: 'rgba(0, 0, 0, 0.02)', borderRadius: 1 }}>
                  <FormControl component="fieldset" sx={{ width: '100%' }}>
                    <FormLabel component="legend" sx={{ fontSize: '1.1rem', fontWeight: 500, mb: 2 }}>
                      Your Decision
                    </FormLabel>
                    <RadioGroup
                      value={validationDecision}
                      onChange={(e) => setValidationDecision(e.target.value as 'accept' | 'partial_reject' | 'complete_reject')}
                    >
                      <FormControlLabel 
                        value="accept" 
                        control={<Radio color="success" />} 
                        label={
                          <Box sx={{ display: 'flex', alignItems: 'center' }}>
                            <ApproveIcon sx={{ color: 'success.main', mr: 1 }} />
                            <Typography fontWeight={500}>Accept and continue</Typography>
                          </Box>
                        }
                        sx={{ mb: 1 }}
                      />
                      <FormControlLabel 
                        value="partial_reject" 
                        control={<Radio color="warning" />} 
                        label={
                          <Box sx={{ display: 'flex', alignItems: 'center' }}>
                            <Typography fontWeight={500}>Reject partially and request additional information</Typography>
                          </Box>
                        }
                        sx={{ mb: 1 }}
                      />
                      <FormControlLabel 
                        value="complete_reject" 
                        control={<Radio color="error" />} 
                        label={
                          <Box sx={{ display: 'flex', alignItems: 'center' }}>
                            <RejectIcon sx={{ color: 'error.main', mr: 1 }} />
                            <Typography fontWeight={500}>Reject completely</Typography>
                          </Box>
                        }
                      />
                    </RadioGroup>
                  </FormControl>
                  
                  {validationDecision !== 'accept' && (
                    <TextField
                      label="Reason for rejection"
                      fullWidth
                      margin="normal"
                      value={validationReason}
                      onChange={(e) => setValidationReason(e.target.value)}
                      required
                      variant="outlined"
                      sx={{ mt: 3 }}
                    />
                  )}
                  
                  {validationDecision === 'partial_reject' && (
                    <>
                      <TextField
                        label="Additional information needed (comma-separated)"
                        fullWidth
                        margin="normal"
                        value={additionalInfo}
                        onChange={(e) => setAdditionalInfo(e.target.value)}
                        required
                        helperText="List specific additional information needed, separated by commas"
                        variant="outlined"
                        multiline
                        rows={2}
                      />
                      
                      <FormControl component="fieldset" sx={{ mt: 3, width: '100%' }}>
                        <FormLabel component="legend" sx={{ fontSize: '1rem', fontWeight: 500, mb: 1 }}>
                          Which verification to rerun?
                        </FormLabel>
                        <RadioGroup
                          value={verificationType}
                          onChange={(e) => setVerificationType(e.target.value as 'general' | 'medical' | 'both')}
                          row
                        >
                          <FormControlLabel 
                            value="general" 
                            control={<Radio />} 
                            label="General verification only" 
                          />
                          <FormControlLabel 
                            value="medical" 
                            control={<Radio />} 
                            label="Medical verification only" 
                          />
                          <FormControlLabel 
                            value="both" 
                            control={<Radio />} 
                            label="Both verifications" 
                          />
                        </RadioGroup>
                      </FormControl>
                    </>
                  )}
                </Paper>
              </>
            )}
          </DialogContent>
          <DialogActions sx={{ px: 3, pb: 3 }}>
            <Button 
              onClick={handleValidationSubmit} 
              variant="contained" 
              color={validationDecision === 'accept' ? 'success' : validationDecision === 'partial_reject' ? 'warning' : 'error'}
              startIcon={validationDecision === 'accept' ? <ApproveIcon /> : <RejectIcon />}
              disabled={isSubmittingValidation}
              sx={{ borderRadius: 28, px: 3 }}
              size="large"
            >
              {isSubmittingValidation ? (
                <>
                  <CircularProgress size={20} sx={{ mr: 1 }} color="inherit" />
                  Submitting...
                </>
              ) : (
                validationDecision === 'accept' ? 'Approve' : 
                validationDecision === 'partial_reject' ? 'Request Additional Info' : 'Reject'
              )}
            </Button>
          </DialogActions>
        </Dialog>
      </Box>
    </Box>
  );
} 