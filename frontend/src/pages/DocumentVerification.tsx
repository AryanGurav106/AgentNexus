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
  VerifiedUser as VerifiedUserIcon,
  Settings as SettingsIcon,
  CheckCircle as ApproveIcon,
  Cancel as RejectIcon,
  Download as DownloadIcon,
  CloudUpload as CloudUploadIcon,
  SportsBasketball as SportIcon,
  Copyright as CopyrightIcon,
  Refresh as RefreshIcon,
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
        flexDirection: 'column',
        justifyContent: 'space-between',
        background: 'linear-gradient(135deg, #f8fafd 0%, #e4ebf5 100%)',
        position: 'relative',
        overflow: 'hidden'
      }}
    >
      {/* Background decorative elements */}
      <Box
        sx={{
          position: 'absolute',
          top: '5%',
          left: '5%',
          width: '300px',
          height: '300px',
          borderRadius: '50%',
          background: 'radial-gradient(circle, rgba(26,58,143,0.05) 0%, rgba(26,58,143,0) 70%)',
          zIndex: 0
        }}
      />
      <Box
        sx={{
          position: 'absolute',
          bottom: '10%',
          right: '5%',
          width: '250px',
          height: '250px',
          borderRadius: '50%',
          background: 'radial-gradient(circle, rgba(230,57,70,0.05) 0%, rgba(230,57,70,0) 70%)',
          zIndex: 0
        }}
      />
      <Box
        sx={{
          position: 'absolute',
          top: '40%',
          right: '10%',
          width: '150px',
          height: '150px',
          borderRadius: '50%',
          background: 'radial-gradient(circle, rgba(26,58,143,0.05) 0%, rgba(26,58,143,0) 70%)',
          zIndex: 0
        }}
      />
      <Box
        sx={{
          position: 'absolute',
          bottom: '30%',
          left: '15%',
          width: '200px',
          height: '200px',
          borderRadius: '50%',
          background: 'radial-gradient(circle, rgba(230,57,70,0.05) 0%, rgba(230,57,70,0) 70%)',
          zIndex: 0
        }}
      />
      
      {/* Background pattern */}
      <Box
        sx={{
          position: 'absolute',
          top: 0,
          left: 0,
          right: 0,
          bottom: 0,
          backgroundImage: 'radial-gradient(rgba(26,58,143,0.03) 1px, transparent 1px)',
          backgroundSize: '20px 20px',
          zIndex: 0
        }}
      />
      
      <Box 
        sx={{
          width: '100%',
          maxWidth: '1400px', // Increased from 1200px for wider content
          mx: 'auto',
          p: { xs: 2, sm: 3, md: 4 },
          flexGrow: 1,
          position: 'relative',
          zIndex: 1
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
            position: 'relative',
            boxShadow: '0 10px 25px rgba(12, 24, 77, 0.2)',
            display: 'flex',
            flexDirection: 'column',
            alignItems: 'center',
            width: '100%'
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
          <Avatar 
            sx={{ 
              bgcolor: 'rgba(255,255,255,0.2)', 
              width: 80, 
              height: 80, 
              mb: 2,
              p: 1.5,
              border: '2px solid rgba(255,255,255,0.3)',
              boxShadow: '0 5px 15px rgba(0,0,0,0.2)'
            }}
          >
            <SportIcon sx={{ fontSize: 40 }} />
          </Avatar>
          <Typography variant="h6" sx={{ position: 'relative', zIndex: 1, mb: 0, textTransform: 'uppercase', letterSpacing: '1px', opacity: 0.9 }}>
            Ministry of Sport
          </Typography>
          <Typography variant="h4" gutterBottom fontWeight="700" sx={{ position: 'relative', zIndex: 1 }}>
            Athlete Document Verification
          </Typography>
          <Typography variant="body1" sx={{ position: 'relative', zIndex: 1 }}>
            Secure document processing and verification system for athlete certifications
          </Typography>
        </Paper>

        {/* Information cards before main content */}
        <Box sx={{ mb: 4, width: '100%' }}>
          <Grid container spacing={3} justifyContent="center" alignItems="stretch">
            <Grid item xs={12} sm={6} md={4}>
              <Paper
                elevation={2}
                sx={{
                  p: 2.5,
                  height: '100%',
                  borderRadius: 2,
                  borderLeft: '4px solid #1a3a8f',
                  display: 'flex',
                  flexDirection: 'column',
                  transition: 'transform 0.3s ease',
                  '&:hover': {
                    transform: 'translateY(-5px)'
                  }
                }}
              >
                <Typography variant="h6" gutterBottom fontWeight="600" color="primary" align="center">
                  Secure Verification
                </Typography>
                <Typography variant="body2" color="text.secondary" align="center">
                  Our system uses advanced algorithms to verify athlete documents with the highest security standards.
                </Typography>
              </Paper>
            </Grid>
            <Grid item xs={12} sm={6} md={4}>
              <Paper
                elevation={2}
                sx={{
                  p: 2.5,
                  height: '100%',
                  borderRadius: 2,
                  borderLeft: '4px solid #e63946',
                  display: 'flex',
                  flexDirection: 'column',
                  transition: 'transform 0.3s ease',
                  '&:hover': {
                    transform: 'translateY(-5px)'
                  }
                }}
              >
                <Typography variant="h6" gutterBottom fontWeight="600" color="secondary" align="center">
                  Streamlined Process
                </Typography>
                <Typography variant="body2" color="text.secondary" align="center">
                  Quick and efficient document processing for athletes, coaches, and sporting organizations.
                </Typography>
              </Paper>
            </Grid>
            <Grid item xs={12} sm={6} md={4}>
              <Paper
                elevation={2}
                sx={{
                  p: 2.5,
                  height: '100%',
                  borderRadius: 2,
                  borderLeft: '4px solid #2e7d32',
                  display: 'flex',
                  flexDirection: 'column',
                  transition: 'transform 0.3s ease',
                  '&:hover': {
                    transform: 'translateY(-5px)'
                  }
                }}
              >
                <Typography variant="h6" gutterBottom fontWeight="600" color="success.dark" align="center">
                  Official Certification
                </Typography>
                <Typography variant="body2" color="text.secondary" align="center">
                  All verifications are officially recognized by the Ministry of Sport and national sporting bodies.
                </Typography>
              </Paper>
            </Grid>
          </Grid>
        </Box>

        {/* Main content grid */}
        <Grid container spacing={3} sx={{ 
          display: 'flex', 
          justifyContent: 'center',
          width: '100%',
          maxWidth: '1220px',
          ml: { xs: 'auto', sm: '30px' },
          mr: 'auto'
        }}>
          <Grid item xs={12} md={6}>
            <Paper 
              elevation={2} 
              sx={{ 
                p: { xs: 2, sm: 3 }, 
                height: '100%', 
                borderRadius: 2,
                boxShadow: '0 4px 20px rgba(0,0,0,0.05)',
                border: '1px solid rgba(0, 0, 0, 0.05)',
                transition: 'transform 0.3s ease, box-shadow 0.3s ease',
                '&:hover': {
                  transform: 'translateY(-5px)',
                  boxShadow: '0 8px 30px rgba(0,0,0,0.1)',
                },
                position: 'relative',
                overflow: 'hidden'
              }}
            >
              {/* Upload Documents section header */}
              <Box sx={{ 
                display: 'flex', 
                alignItems: 'center', 
                justifyContent: 'space-between',
                mb: 3, 
                pb: 2,
                borderBottom: '1px solid rgba(0, 0, 0, 0.08)',
                position: 'relative',
                zIndex: 1
              }}>
                <Box sx={{ display: 'flex', alignItems: 'center' }}>
                  <Avatar sx={{ 
                    bgcolor: 'rgba(26, 58, 143, 0.1)', 
                    color: 'primary.main', 
                    mr: 1.5,
                    width: 42,
                    height: 42,
                    boxShadow: '0 4px 8px rgba(26, 58, 143, 0.15)',
                    border: '2px solid rgba(26, 58, 143, 0.2)',
                    animation: 'pulse 2s infinite',
                    '@keyframes pulse': {
                      '0%': {
                        boxShadow: '0 0 0 0 rgba(26, 58, 143, 0.4)'
                      },
                      '70%': {
                        boxShadow: '0 0 0 10px rgba(26, 58, 143, 0)'
                      },
                      '100%': {
                        boxShadow: '0 0 0 0 rgba(26, 58, 143, 0)'
                      }
                    }
                  }}>
                    <CloudUploadIcon sx={{ fontSize: 22, filter: 'drop-shadow(0 2px 3px rgba(26, 58, 143, 0.2))' }} />
                  </Avatar>
                  <Typography variant="h6" fontWeight="600">
                    Upload Documents
                  </Typography>
                </Box>
                <Box sx={{ display: 'flex', alignItems: 'center' }}>
                  <Typography variant="body2" color="text.secondary" sx={{ mr: 1 }}>
                    {directoryStatus?.document_count || 0} document(s)
                  </Typography>
                  <IconButton size="small" onClick={fetchDocuments}>
                    <RefreshIcon fontSize="small" />
                  </IconButton>
                  <IconButton size="small" onClick={updateStorageDirectory}>
                    <SettingsIcon fontSize="small" />
                  </IconButton>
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
                  transition: 'all 0.3s ease',
                  cursor: 'pointer',
                  '&:hover': {
                    borderColor: 'primary.main',
                    bgcolor: 'rgba(25, 118, 210, 0.05)',
                    transform: 'scale(1.02)'
                  }
                }}
              >
                <CloudUploadIcon 
                  sx={{ 
                    fontSize: 40, 
                    color: 'primary.main', 
                    mb: 2, 
                    opacity: 0.7,
                    animation: 'float 3s ease-in-out infinite',
                    '@keyframes float': {
                      '0%': {
                        transform: 'translateY(0px)'
                      },
                      '50%': {
                        transform: 'translateY(-10px)'
                      },
                      '100%': {
                        transform: 'translateY(0px)'
                      }
                    }
                  }} 
                />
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

          <Grid item xs={12} md={6}>
            <Paper 
              elevation={2} 
              sx={{ 
                p: { xs: 2, sm: 3 }, 
                height: '100%', 
                borderRadius: 2,
                boxShadow: '0 4px 20px rgba(0,0,0,0.05)',
                border: '1px solid rgba(0, 0, 0, 0.05)',
                display: 'flex',
                flexDirection: 'column',
                transition: 'transform 0.3s ease, box-shadow 0.3s ease',
                '&:hover': {
                  transform: 'translateY(-5px)',
                  boxShadow: '0 8px 30px rgba(0,0,0,0.1)',
                },
                position: 'relative',
                overflow: 'hidden'
              }}
            >
              {/* Verification section header */}
              <Box sx={{ 
                display: 'flex', 
                alignItems: 'center', 
                justifyContent: 'space-between',
                mb: 3, 
                pb: 2,
                borderBottom: '1px solid rgba(0, 0, 0, 0.08)',
                position: 'relative',
                zIndex: 1
              }}>
                <Box sx={{ display: 'flex', alignItems: 'center' }}>
                  <Avatar sx={{ 
                    bgcolor: 'rgba(230, 57, 70, 0.1)', 
                    color: '#e63946', 
                    mr: 1.5,
                    width: 42,
                    height: 42,
                    boxShadow: '0 4px 8px rgba(230, 57, 70, 0.15)',
                    border: '2px solid rgba(230, 57, 70, 0.2)'
                  }}>
                    <VerifiedUserIcon sx={{ fontSize: 22, filter: 'drop-shadow(0 2px 3px rgba(230, 57, 70, 0.2))' }} />
                  </Avatar>
                  <Typography variant="h6" fontWeight="600">
                    Verification
                  </Typography>
                </Box>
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

        {/* How it Works Section */}
        <Box sx={{ mt: 6, mb: 6, width: '100%' }}>
          <Typography variant="h5" gutterBottom fontWeight="700" color="primary.dark" textAlign="center" sx={{ mb: 4 }}>
            How It Works
          </Typography>
          
          <Grid container spacing={4} justifyContent="center">
            <Grid item xs={12} sm={6} md={3}>
              <Box sx={{ 
                display: 'flex', 
                flexDirection: 'column', 
                alignItems: 'center',
                textAlign: 'center',
                p: 2
              }}>
                <Avatar
                  sx={{
                    width: 60,
                    height: 60,
                    bgcolor: 'primary.light',
                    mb: 2,
                    boxShadow: '0 4px 10px rgba(26,58,143,0.2)'
                  }}
                >
                  <Typography variant="h5" color="white" fontWeight="bold">1</Typography>
                </Avatar>
                <Typography variant="h6" gutterBottom fontWeight="600">
                  Upload Documents
                </Typography>
                <Typography variant="body2" color="text.secondary">
                  Submit your athletic certification documents through our secure upload system.
                </Typography>
              </Box>
            </Grid>
            
            <Grid item xs={12} sm={6} md={3}>
              <Box sx={{ 
                display: 'flex', 
                flexDirection: 'column', 
                alignItems: 'center',
                textAlign: 'center',
                p: 2
              }}>
                <Avatar
                  sx={{
                    width: 60,
                    height: 60,
                    bgcolor: 'secondary.light',
                    mb: 2,
                    boxShadow: '0 4px 10px rgba(230,57,70,0.2)'
                  }}
                >
                  <Typography variant="h5" color="white" fontWeight="bold">2</Typography>
                </Avatar>
                <Typography variant="h6" gutterBottom fontWeight="600">
                  Automated Verification
                </Typography>
                <Typography variant="body2" color="text.secondary">
                  Our AI-powered system verifies your documents according to official standards.
                </Typography>
              </Box>
            </Grid>
            
            <Grid item xs={12} sm={6} md={3}>
              <Box sx={{ 
                display: 'flex', 
                flexDirection: 'column', 
                alignItems: 'center',
                textAlign: 'center',
                p: 2
              }}>
                <Avatar
                  sx={{
                    width: 60,
                    height: 60,
                    bgcolor: 'success.light',
                    mb: 2,
                    boxShadow: '0 4px 10px rgba(46,125,50,0.2)'
                  }}
                >
                  <Typography variant="h5" color="white" fontWeight="bold">3</Typography>
                </Avatar>
                <Typography variant="h6" gutterBottom fontWeight="600">
                  Receive Certification
                </Typography>
                <Typography variant="body2" color="text.secondary">
                  Get your official verification results and certification from the Ministry of Sport.
                </Typography>
              </Box>
            </Grid>

            <Grid item xs={12} sm={6} md={3}>
              <Box sx={{ 
                display: 'flex', 
                flexDirection: 'column', 
                alignItems: 'center',
                textAlign: 'center',
                p: 2
              }}>
                <Avatar
                  sx={{
                    width: 60,
                    height: 60,
                    bgcolor: 'info.light',
                    mb: 2,
                    boxShadow: '0 4px 10px rgba(25,118,210,0.2)'
                  }}
                >
                  <Typography variant="h5" color="white" fontWeight="bold">4</Typography>
                </Avatar>
                <Typography variant="h6" gutterBottom fontWeight="600">
                  Download or Share
                </Typography>
                <Typography variant="body2" color="text.secondary">
                  Download your certificate or add it to DigiLocker for secure digital access.
                </Typography>
              </Box>
            </Grid>
          </Grid>
        </Box>

        {status && (
          <Alert 
            severity={status.type} 
            sx={{ 
              mt: 3,
              mb: 3,
              borderRadius: 2,
              boxShadow: '0 2px 8px rgba(0,0,0,0.1)',
              animation: 'fadeIn 0.5s ease-in-out',
              '@keyframes fadeIn': {
                '0%': {
                  opacity: 0,
                  transform: 'translateY(10px)'
                },
                '100%': {
                  opacity: 1,
                  transform: 'translateY(0)'
                }
              }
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
              border: '1px solid rgba(0, 0, 0, 0.05)',
              animation: 'slideIn 0.5s ease-in-out',
              '@keyframes slideIn': {
                '0%': {
                  opacity: 0,
                  transform: 'translateY(20px)'
                },
                '100%': {
                  opacity: 1,
                  transform: 'translateY(0)'
                }
              }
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
                
                // Check if there's a certificate path in the output
                const hasCertificate = parsedOutput.certificate_path || 
                  (parsedOutput.certification_output && parsedOutput.certification_output.certificate_path);
                
                const certificatePath = parsedOutput.certificate_path || 
                  (parsedOutput.certification_output && parsedOutput.certification_output.certificate_path);
                
                // Create a modified output object without the certificate path for display
                const displayOutput = { ...parsedOutput };
                
                // Remove certificate path from display (keep it for button functionality)
                if (displayOutput.certificate_path) {
                  delete displayOutput.certificate_path;
                } else if (displayOutput.certification_output && displayOutput.certification_output.certificate_path) {
                  delete displayOutput.certification_output.certificate_path;
                  // If certification_output is now empty, remove it
                  if (Object.keys(displayOutput.certification_output).length === 0) {
                    delete displayOutput.certification_output;
                  }
                }
                
                return (
                  <Box>
                    {/* Certificate buttons section if a certificate is available */}
                    {hasCertificate && (
                      <Paper 
                        variant="outlined"
                        sx={{
                          p: 2,
                          mb: 3,
                          bgcolor: 'primary.50',
                          borderRadius: 1,
                          borderColor: 'primary.200',
                          display: 'flex',
                          flexDirection: { xs: 'column', sm: 'row' },
                          alignItems: 'center',
                          justifyContent: 'space-between',
                          gap: 2
                        }}
                      >
                        <Box>
                          <Typography variant="subtitle1" fontWeight="600" color="primary.dark">
                            Athlete Verification Certificate
                          </Typography>
                          <Typography variant="body2" color="text.secondary">
                            Your certificate has been generated successfully
                          </Typography>
                        </Box>
                        <Box sx={{ display: 'flex', gap: 2 }}>
                          <Button
                            variant="contained"
                            color="primary"
                            startIcon={<DownloadIcon />}
                            onClick={() => {
                              // Create a link to download the certificate
                              const link = document.createElement('a');
                              link.href = `/api/certificates/download?path=${encodeURIComponent(certificatePath)}`;
                              link.download = 'athlete_certificate.png';
                              document.body.appendChild(link);
                              link.click();
                              document.body.removeChild(link);
                            }}
                            sx={{ borderRadius: 28, px: 2 }}
                          >
                            Download
                          </Button>
                          <Button
                            variant="outlined"
                            color="secondary"
                            startIcon={<CloudUploadIcon />}
                            onClick={() => {
                              // Handle DigiLocker integration
                              // For now just show an alert
                              setStatus({
                                type: 'info',
                                message: 'DigiLocker integration will be available soon.'
                              });
                            }}
                            sx={{ borderRadius: 28, px: 2 }}
                          >
                            Add to DigiLocker
                          </Button>
                        </Box>
                      </Paper>
                    )}

                    {/* Display the rest of the verification output */}
                    {Object.entries(displayOutput).map(([section, content]) => (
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
                          {typeof content === 'object' && content !== null ? (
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
                                      typeof value === 'object' && value !== null ? 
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
                // If it's not valid JSON, or any error occurs, check for certificate paths in the string
                const certificatePathRegex = /[Cc]ertificate\s+saved\s+to\s+([^\n]+?\.png)/;
                const match = String(verificationOutput).match(certificatePathRegex);
                const certificatePath = match ? match[1] : null;

                if (certificatePath) {
                  // Generate a clean message without the certificate path
                  const cleanMessage = String(verificationOutput)
                    .replace(certificatePathRegex, 'Certificate generated successfully');
                  
                  return (
                    <Box>
                      {/* Certificate buttons section */}
                      <Paper 
                        variant="outlined"
                        sx={{
                          p: 2,
                          mb: 3,
                          bgcolor: 'primary.50',
                          borderRadius: 1,
                          borderColor: 'primary.200',
                          display: 'flex',
                          flexDirection: { xs: 'column', sm: 'row' },
                          alignItems: 'center',
                          justifyContent: 'space-between',
                          gap: 2
                        }}
                      >
                        <Box>
                          <Typography variant="subtitle1" fontWeight="600" color="primary.dark">
                            Athlete Verification Certificate
                          </Typography>
                          <Typography variant="body2" color="text.secondary">
                            Your certificate has been generated successfully
                          </Typography>
                        </Box>
                        <Box sx={{ display: 'flex', gap: 2 }}>
                          <Button
                            variant="contained"
                            color="primary"
                            startIcon={<DownloadIcon />}
                            onClick={() => {
                              // Create a link to download the certificate
                              const link = document.createElement('a');
                              link.href = `/api/certificates/download?path=${encodeURIComponent(certificatePath)}`;
                              link.download = 'athlete_certificate.png';
                              document.body.appendChild(link);
                              link.click();
                              document.body.removeChild(link);
                            }}
                            sx={{ borderRadius: 28, px: 2 }}
                          >
                            Download
                          </Button>
                          <Button
                            variant="outlined"
                            color="secondary"
                            startIcon={<CloudUploadIcon />}
                            onClick={() => {
                              // Handle DigiLocker integration
                              // For now just show an alert
                              setStatus({
                                type: 'info',
                                message: 'DigiLocker integration will be available soon.'
                              });
                            }}
                            sx={{ borderRadius: 28, px: 2 }}
                          >
                            Add to DigiLocker
                          </Button>
                        </Box>
                      </Paper>
                      
                      {/* Display the cleaned message */}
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
                          {cleanMessage}
                        </Typography>
                      </Paper>
                    </Box>
                  );
                }
                
                // If no certificate path is found, display the original message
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
      
      {/* Footer with more content */}
      <Box 
        component="footer" 
        sx={{
          width: '100%',
          backgroundColor: 'rgba(12, 24, 77, 0.03)',
          p: 3,
          pt: 4,
          borderTop: '1px solid rgba(0, 0, 0, 0.05)',
          mt: 4,
          position: 'relative',
          zIndex: 1
        }}
      >
        <Box 
          sx={{
            maxWidth: '1400px', // Increased from 1200px for wider content
            mx: 'auto',
            px: 2
          }}
        >
          <Grid container spacing={3} sx={{ mb: 3 }}>
            <Grid item xs={12} md={4}>
              <Box sx={{ display: 'flex', alignItems: 'center', mb: 2 }}>
                <SportIcon sx={{ mr: 1, fontSize: 24, color: 'primary.main' }} />
                <Typography variant="h6" color="primary.main" fontWeight={600}>
                  Ministry of Sport
                </Typography>
              </Box>
              <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
                Official document verification portal for athletes and sporting organizations nationwide.
              </Typography>
            </Grid>
            <Grid item xs={12} sm={6} md={4}>
              <Typography variant="subtitle1" fontWeight={600} gutterBottom>
                Quick Links
              </Typography>
              <Box component="ul" sx={{ p: 0, m: 0, listStyle: 'none' }}>
                <Box component="li" sx={{ mb: 1 }}>
                  <Typography variant="body2" color="text.secondary" sx={{ cursor: 'pointer', '&:hover': { color: 'primary.main' } }}>
                    Help & Documentation
                  </Typography>
                </Box>
                <Box component="li" sx={{ mb: 1 }}>
                  <Typography variant="body2" color="text.secondary" sx={{ cursor: 'pointer', '&:hover': { color: 'primary.main' } }}>
                    Privacy Policy
                  </Typography>
                </Box>
                <Box component="li" sx={{ mb: 1 }}>
                  <Typography variant="body2" color="text.secondary" sx={{ cursor: 'pointer', '&:hover': { color: 'primary.main' } }}>
                    Terms of Service
                  </Typography>
                </Box>
              </Box>
            </Grid>
            <Grid item xs={12} sm={6} md={4}>
              <Typography variant="subtitle1" fontWeight={600} gutterBottom>
                Contact
              </Typography>
              <Box component="ul" sx={{ p: 0, m: 0, listStyle: 'none' }}>
                <Box component="li" sx={{ mb: 1 }}>
                  <Typography variant="body2" color="text.secondary">
                    Email: support@ministryofsport.gov
                  </Typography>
                </Box>
                <Box component="li" sx={{ mb: 1 }}>
                  <Typography variant="body2" color="text.secondary">
                    Phone: +1 (555) 123-4567
                  </Typography>
                </Box>
                <Box component="li" sx={{ mb: 1 }}>
                  <Typography variant="body2" color="text.secondary">
                    Hours: Mon-Fri, 9:00 AM - 5:00 PM
                  </Typography>
                </Box>
              </Box>
            </Grid>
          </Grid>
          
          <Divider sx={{ my: 2 }} />
          
          <Box sx={{ display: 'flex', flexDirection: { xs: 'column', sm: 'row' }, justifyContent: 'space-between', alignItems: 'center' }}>
            <Box sx={{ display: 'flex', alignItems: 'center', mb: { xs: 2, sm: 0 } }}>
              <CopyrightIcon sx={{ mr: 0.5, fontSize: 16, color: 'text.secondary' }} />
              <Typography variant="body2" color="text.secondary">
                {new Date().getFullYear()} Ministry of Sport. All rights reserved.
              </Typography>
            </Box>
            <Box sx={{ display: 'flex', alignItems: 'center' }}>
              <Typography variant="body2" color="text.secondary">
                Athlete Document Verification Portal v1.0
              </Typography>
            </Box>
          </Box>
        </Box>
      </Box>
    </Box>
  );
} 