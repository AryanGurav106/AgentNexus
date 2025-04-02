import React from 'react';
import { Box, Stepper, Step, StepLabel, StepContent, Typography, Chip } from '@mui/material';
import { Step as StepType } from '../types/websocket';

interface VerificationStepsProps {
  steps: StepType[];
}

// Map status to color
const getStatusColor = (status: string) => {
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

const VerificationSteps: React.FC<VerificationStepsProps> = ({ steps }) => {
  return (
    <Stepper orientation="vertical">
      {steps.map((step, index) => (
        <Step 
          key={index} 
          active={step.status === 'in_progress'} 
          completed={step.status === 'completed'}
        >
          <StepLabel error={step.status === 'failed'}>
            <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
              <Typography fontWeight={500}>
                {step.description}
              </Typography>
              <Chip 
                size="small" 
                color={getStatusColor(step.status)} 
                label={step.status.replace('_', ' ')}
                sx={{ textTransform: 'capitalize' }}
              />
            </Box>
          </StepLabel>
          <StepContent>
            <Box>
              <Typography variant="caption" color="text.secondary">
                {new Date(step.timestamp).toLocaleString()}
              </Typography>
            </Box>
          </StepContent>
        </Step>
      ))}
    </Stepper>
  );
};

export default VerificationSteps; 