import React, { useState, useEffect } from 'react';
import {
  Box, Grid, Card, CardContent, Typography, Chip, IconButton,
  Table, TableBody, TableCell, TableContainer, TableHead, TableRow,
  Paper, Button, Dialog, DialogTitle, DialogContent, DialogActions,
  TextField, LinearProgress, Alert, Fab, Tooltip, CircularProgress
} from '@mui/material';
import {
  Refresh, Email, Send, Visibility, TrendingUp, TrendingDown,
  Schedule, CheckCircle, ErrorOutline
} from '@mui/icons-material';
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip as RechartsTooltip, ResponsiveContainer,
  PieChart, Pie, Cell, LineChart, Line, Area, AreaChart
} from 'recharts';
import { format } from 'date-fns';
import { useQuery, useMutation, useQueryClient } from 'react-query';
import { api } from '../utils/api';
import { Email as EmailType, DashboardStats } from '../utils/types';

const Dashboard: React.FC = () => {
  const [selectedEmail, setSelectedEmail] = useState<EmailType | null>(null);
  const [responseDialog, setResponseDialog] = useState(false);
  const [editedResponse, setEditedResponse] = useState('');
  const [autoRefresh, setAutoRefresh] = useState(true);
  
  const queryClient = useQueryClient();

  // Fetch emails
  const {
    data: emails,
    isLoading: emailsLoading,
    error: emailsError,
    refetch: refetchEmails
  } = useQuery<EmailType[]>('emails', api.getEmails, {
    refetchInterval: autoRefresh ? 30000 : false, // 30 seconds
    staleTime: 10000
  });

  // Fetch dashboard stats
  const {
    data: stats,
    isLoading: statsLoading,
    error: statsError
  } = useQuery<DashboardStats>('dashboardStats', api.getDashboardStats, {
    refetchInterval: autoRefresh ? 30000 : false,
    staleTime: 15000
  });

  // Send response mutation
  const sendResponseMutation = useMutation(
    ({ emailId, responseText, recipient }: { emailId: string; responseText: string; recipient: string }) =>
      api.sendResponse(emailId, responseText, recipient),
    {
      onSuccess: () => {
        setResponseDialog(false);
        queryClient.invalidateQueries('emails');
        queryClient.invalidateQueries('dashboardStats');
      },
      onError: (error) => {
        console.error('Error sending response:', error);
      }
    }
  );

  // Process emails mutation
  const processEmailsMutation = useMutation(
    () => api.processEmails(),
    {
      onSuccess: () => {
        queryClient.invalidateQueries('emails');
        queryClient.invalidateQueries('dashboardStats');
      }
    }
  );

  const handleEmailClick = (email: EmailType) => {
    setSelectedEmail(email);
    setEditedResponse(email.ai_response || '');
    setResponseDialog(true);
  };

  const handleSendResponse = async () => {
    if (!selectedEmail || !editedResponse.trim()) return;
    
    try {
      await sendResponseMutation.mutateAsync({
        emailId: selectedEmail.id,
        responseText: editedResponse,
        recipient: selectedEmail.sender
      });
    } catch (error) {
      console.error('Error sending response:', error);
    }
  };

  const getSentimentColor = (sentiment: string) => {
    switch (sentiment.toLowerCase()) {
      case 'positive': return 'success';
      case 'negative': return 'error';
      default: return 'default';
    }
  };

  const getPriorityColor = (priority: string) => {
    switch (priority.toLowerCase()) {
      case 'urgent': return 'error';
      case 'high': return 'warning';
      case 'normal': return 'primary';
      default: return 'default';
    }
  };

  const getSentimentIcon = (sentiment: string) => {
    switch (sentiment.toLowerCase()) {
      case 'positive': return <TrendingUp />;
      case 'negative': return <TrendingDown />;
      default: return <Schedule />;
    }
  };

  // Chart colors
  const chartColors = ['#8884d8', '#82ca9d', '#ffc658', '#ff7c7c'];

  if (emailsLoading || statsLoading) {
    return (
      <Box sx={{ 
        display: 'flex', 
        justifyContent: 'center', 
        alignItems: 'center', 
        minHeight: '60vh',
        flexDirection: 'column',
        gap: 2
      }}>
        <CircularProgress size={60} />
        <Typography variant="h6">Loading dashboard data...</Typography>
      </Box>
    );
  }

  if (emailsError || statsError) {
    return (
      <Box sx={{ p: 3 }}>
        <Alert severity="error">
          Error loading dashboard data. Please check your connection and try again.
        </Alert>
      </Box>
    );
  }

  return (
    <Box sx={{ flexGrow: 1, p: 3, backgroundColor: '#f5f5f5', minHeight: '100vh' }}>
      {/* Header */}
      <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 3 }}>
        <Typography variant="h4" component="h1" fontWeight="bold">
          AI Email Assistant Dashboard
        </Typography>
        <Box sx={{ display: 'flex', gap: 1 }}>
          <Tooltip title={autoRefresh ? "Auto-refresh ON" : "Auto-refresh OFF"}>
            <IconButton 
              color={autoRefresh ? "primary" : "default"}
              onClick={() => setAutoRefresh(!autoRefresh)}
            >
              <Schedule />
            </IconButton>
          </Tooltip>
          <Tooltip title="Refresh Data">
            <IconButton onClick={() => refetchEmails()} disabled={emailsLoading}>
              <Refresh />
            </IconButton>
          </Tooltip>
          <Button 
            variant="contained" 
            startIcon={<Email />}
            onClick={() => processEmailsMutation.mutate()}
            disabled={processEmailsMutation.isLoading}
          >
            {processEmailsMutation.isLoading ? 'Processing...' : 'Process New Emails'}
          </Button>
        </Box>
      </Box>

      {/* Stats Cards */}
      <Grid container spacing={3} sx={{ mb: 3 }}>
        <Grid item xs={12} sm={6} md={3}>
          <Card elevation={3}>
            <CardContent>
              <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <Box>
                  <Typography color="textSecondary" gutterBottom variant="body2">
                    Total Emails
                  </Typography>
                  <Typography variant="h4" component="div" fontWeight="bold">
                    {stats?.total_emails || 0}
                  </Typography>
                </Box>
                <Email sx={{ fontSize: 40, color: '#1976d2' }} />
              </Box>
            </CardContent>
          </Card>
        </Grid>
        
        <Grid item xs={12} sm={6} md={3}>
          <Card elevation={3}>
            <CardContent>
              <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <Box>
                  <Typography color="textSecondary" gutterBottom variant="body2">
                    Pending
                  </Typography>
                  <Typography variant="h4" component="div" fontWeight="bold" color="warning.main">
                    {stats?.pending_emails || 0}
                  </Typography>
                </Box>
                <Schedule sx={{ fontSize: 40, color: '#ed6c02' }} />
              </Box>
            </CardContent>
          </Card>
        </Grid>
        
        <Grid item xs={12} sm={6} md={3}>
          <Card elevation={3}>
            <CardContent>
              <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <Box>
                  <Typography color="textSecondary" gutterBottom variant="body2">
                    Resolved Today
                  </Typography>
                  <Typography variant="h4" component="div" fontWeight="bold" color="success.main">
                    {stats?.resolved_emails || 0}
                  </Typography>
                </Box>
                <CheckCircle sx={{ fontSize: 40, color: '#2e7d32' }} />
              </Box>
            </CardContent>
          </Card>
        </Grid>
        
        <Grid item xs={12} sm={6} md={3}>
          <Card elevation={3}>
            <CardContent>
              <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <Box>
                  <Typography color="textSecondary" gutterBottom variant="body2">
                    Success Rate
                  </Typography>
                  <Typography variant="h4" component="div" fontWeight="bold" color="primary.main">
                    {((stats?.success_rate || 0) * 100).toFixed(1)}%
                  </Typography>
                </Box>
                <TrendingUp sx={{ fontSize: 40, color: '#1976d2' }} />
              </Box>
            </CardContent>
          </Card>
        </Grid>
      </Grid>

      {/* Charts */}
      <Grid container spacing={3} sx={{ mb: 3 }}>
        <Grid item xs={12} md={6}>
          <Card elevation={3}>
            <CardContent>
              <Typography variant="h6" gutterBottom fontWeight="bold">
                Sentiment Analysis
              </Typography>
              <ResponsiveContainer width="100%" height={300}>
                <PieChart>
                  <Pie
                    data={Object.entries(stats?.sentiment_breakdown || {}).map(([key, value], index) => ({
                      name: key.charAt(0).toUpperCase() + key.slice(1),
                      value,
                      color: chartColors[index]
                    }))}
                    cx="50%"
                    cy="50%"
                    outerRadius={80}
                    dataKey="value"
                    label={({ name, percent }) => `${name} ${(percent * 100).toFixed(0)}%`}
                  >
                    {Object.entries(stats?.sentiment_breakdown || {}).map((entry, index) => (
                      <Cell key={`cell-${index}`} fill={chartColors[index]} />
                    ))}
                  </Pie>
                  <RechartsTooltip />
                </PieChart>
              </ResponsiveContainer>
            </CardContent>
          </Card>
        </Grid>
        
        <Grid item xs={12} md={6}>
          <Card elevation={3}>
            <CardContent>
              <Typography variant="h6" gutterBottom fontWeight="bold">
                Priority Distribution
              </Typography>
              <ResponsiveContainer width="100%" height={300}>
                <BarChart data={Object.entries(stats?.priority_breakdown || {}).map(([key, value]) => ({
                  name: key.charAt(0).toUpperCase() + key.slice(1),
                  value
                }))}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="name" />
                  <YAxis />
                  <RechartsTooltip />
                  <Bar dataKey="value" fill="#8884d8" />
                </BarChart>
              </ResponsiveContainer>
            </CardContent>
          </Card>
        </Grid>
      </Grid>

      {/* Email Table */}
      <Card elevation={3}>
        <CardContent>
          <Typography variant="h6" gutterBottom fontWeight="bold">
            Support Emails ({emails?.length || 0})
          </Typography>
          <TableContainer component={Paper} elevation={0}>
            <Table>
              <TableHead>
                <TableRow>
                  <TableCell><strong>Subject</strong></TableCell>
                  <TableCell><strong>Sender</strong></TableCell>
                  <TableCell><strong>Date</strong></TableCell>
                  <TableCell><strong>Sentiment</strong></TableCell>
                  <TableCell><strong>Priority</strong></TableCell>
                  <TableCell><strong>Category</strong></TableCell>
                  <TableCell><strong>Actions</strong></TableCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {emails?.map((email) => (
                  <TableRow key={email.id} hover sx={{ '&:hover': { backgroundColor: '#f5f5f5' } }}>
                    <TableCell>
                      <Typography variant="body2" noWrap sx={{ maxWidth: 200 }}>
                        {email.subject}
                      </Typography>
                    </TableCell>
                    <TableCell>{email.sender}</TableCell>
                    <TableCell>
                      {format(new Date(email.date), 'MMM dd, HH:mm')}
                    </TableCell>
                    <TableCell>
                      <Chip 
                        icon={getSentimentIcon(email.sentiment)}
                        label={`${email.sentiment} (${(email.sentiment_confidence * 100).toFixed(0)}%)`}
                        color={getSentimentColor(email.sentiment) as any}
                        size="small"
                        variant="outlined"
                      />
                    </TableCell>
                    <TableCell>
                      <Chip 
                        label={email.priority}
                        color={getPriorityColor(email.priority) as any}
                        size="small"
                      />
                    </TableCell>
                    <TableCell>
                      <Chip 
                        label={email.category || 'General'}
                        variant="outlined"
                        size="small"
                      />
                    </TableCell>
                    <TableCell>
                      <Button 
                        variant="outlined" 
                        size="small"
                        startIcon={<Visibility />}
                        onClick={() => handleEmailClick(email)}
                      >
                        View & Respond
                      </Button>
                    </TableCell>
                  </TableRow>
                ))}
                {(!emails || emails.length === 0) && (
                  <TableRow>
                    <TableCell colSpan={7} align="center">
                      <Typography variant="body2" color="textSecondary">
                        No emails found. Click "Process New Emails" to fetch recent emails.
                      </Typography>
                    </TableCell>
                  </TableRow>
                )}
              </TableBody>
            </Table>
          </TableContainer>
        </CardContent>
      </Card>

      {/* Response Dialog */}
      <Dialog 
        open={responseDialog} 
        onClose={() => setResponseDialog(false)}
        maxWidth="md"
        fullWidth
        PaperProps={{ elevation: 8 }}
      >
        <DialogTitle sx={{ borderBottom: 1, borderColor: 'divider' }}>
          <Typography variant="h6">
            Email Response - {selectedEmail?.subject}
          </Typography>
          <Typography variant="body2" color="textSecondary">
            From: {selectedEmail?.sender}
          </Typography>
        </DialogTitle>
        <DialogContent sx={{ mt: 2 }}>
          {/* Email Details */}
          <Box sx={{ mb: 3 }}>
            <Typography variant="subtitle2" gutterBottom>
              Email Details:
            </Typography>
            <Box sx={{ display: 'flex', gap: 1, mb: 2 }}>
              <Chip 
                icon={getSentimentIcon(selectedEmail?.sentiment || 'neutral')}
                label={`${selectedEmail?.sentiment} (${((selectedEmail?.sentiment_confidence || 0) * 100).toFixed(0)}%)`}
                color={getSentimentColor(selectedEmail?.sentiment || 'neutral') as any}
                size="small"
              />
              <Chip 
                label={selectedEmail?.priority || 'normal'}
                color={getPriorityColor(selectedEmail?.priority || 'normal') as any}
                size="small"
              />
              <Chip 
                label={selectedEmail?.category || 'General'}
                variant="outlined"
                size="small"
              />
            </Box>
            <Typography variant="body2" sx={{ mb: 2, p: 2, bgcolor: 'grey.100', borderRadius: 1 }}>
              {selectedEmail?.body}
            </Typography>
            {selectedEmail?.keywords && selectedEmail.keywords.length > 0 && (
              <Box>
                <Typography variant="caption" display="block" gutterBottom>
                  Keywords: {selectedEmail.keywords.join(', ')}
                </Typography>
              </Box>
            )}
          </Box>

          {/* AI Response */}
          <Typography variant="subtitle2" gutterBottom>
            AI Generated Response (Editable):
          </Typography>
          <TextField
            multiline
            rows={8}
            fullWidth
            value={editedResponse}
            onChange={(e) => setEditedResponse(e.target.value)}
            variant="outlined"
            placeholder="AI response will appear here..."
            sx={{ mb: 2 }}
          />
          
          {selectedEmail?.ai_confidence && (
            <Typography variant="caption" color="textSecondary">
              AI Confidence: {(selectedEmail.ai_confidence * 100).toFixed(0)}%
            </Typography>
          )}
        </DialogContent>
        <DialogActions sx={{ borderTop: 1, borderColor: 'divider', p: 3 }}>
          <Button onClick={() => setResponseDialog(false)}>
            Cancel
          </Button>
          <Button 
            onClick={handleSendResponse} 
            variant="contained"
            startIcon={<Send />}
            disabled={!editedResponse.trim() || sendResponseMutation.isLoading}
          >
            {sendResponseMutation.isLoading ? 'Sending...' : 'Send Response'}
          </Button>
        </DialogActions>
      </Dialog>

      {/* Floating Action Button for Quick Process */}
      <Fab 
        color="primary" 
        aria-label="process emails"
        sx={{ position: 'fixed', bottom: 16, right: 16 }}
        onClick={() => processEmailsMutation.mutate()}
        disabled={processEmailsMutation.isLoading}
      >
        {processEmailsMutation.isLoading ? <CircularProgress size={24} /> : <Refresh />}
      </Fab>
    </Box>
  );
};

export default Dashboard;