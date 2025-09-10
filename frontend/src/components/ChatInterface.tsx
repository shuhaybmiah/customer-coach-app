import React, { useState, useRef, useEffect } from 'react';
import {
  Box,
  Paper,
  TextField,
  Button,
  Typography,
  List,
  ListItem,
  Avatar,
  Chip,
  CircularProgress,
  Accordion,
  AccordionSummary,
  AccordionDetails,
  Alert,
  LinearProgress,
} from '@mui/material';
import {
  Send as SendIcon,
  Person as PersonIcon,
  SmartToy as BotIcon,
  ExpandMore as ExpandMoreIcon,
  Quiz as QuizIcon,
  Stop as StopIcon,
} from '@mui/icons-material';
import ReactMarkdown from 'react-markdown';
import { ChatMessage, ChatResponse } from '../types';
import { chatService } from '../services/api';

interface ChatInterfaceProps {
  sessionId?: string;
}

// Custom components for ReactMarkdown to ensure proper formatting
const markdownComponents = {
  ul: ({ children }: any) => (
    <ul style={{ marginLeft: '20px', marginBottom: '16px', lineHeight: '1.6' }}>
      {children}
    </ul>
  ),
  ol: ({ children }: any) => (
    <ol style={{ marginLeft: '20px', marginBottom: '16px', lineHeight: '1.6' }}>
      {children}
    </ol>
  ),
  li: ({ children }: any) => (
    <li style={{ marginBottom: '8px', listStyleType: 'disc' }}>
      {children}
    </li>
  ),
  p: ({ children }: any) => (
    <p style={{ marginBottom: '12px', lineHeight: '1.6' }}>
      {children}
    </p>
  ),
  h1: ({ children }: any) => (
    <Typography variant="h4" component="h1" gutterBottom sx={{ fontWeight: 'bold', mt: 2 }}>
      {children}
    </Typography>
  ),
  h2: ({ children }: any) => (
    <Typography variant="h5" component="h2" gutterBottom sx={{ fontWeight: 'bold', mt: 2 }}>
      {children}
    </Typography>
  ),
  h3: ({ children }: any) => (
    <Typography variant="h6" component="h3" gutterBottom sx={{ fontWeight: 'bold', mt: 1.5 }}>
      {children}
    </Typography>
  ),
  strong: ({ children }: any) => (
    <strong style={{ fontWeight: 'bold' }}>
      {children}
    </strong>
  ),
};

// 20 predefined questions for the automated quiz
const PREDEFINED_QUESTIONS = [
  "How will introducing a new family bundle affect overall customer satisfaction?",
  "What is the likely churn impact if we increase prices on entry-level mobile plans by 5%?",
  "How would removing free international roaming affect loyalty?",
  "What proportion of customers are dissatisfied with latency issues, and how would fixing this affect retention?",
  "How will reducing in-store customer service hours impact customer satisfaction?",
  "If we launch a loyalty rewards programme, which type of customers are most likely to engage?",
  "What's the projected impact on NPS if we simplify the bill format?",
  "How would longer installation times affect customer satisfaction?",
  "What's the potential reputational risk if we discontinue paper billing?",
  "How would bundling streaming services with broadband affect retention?",
  "What's the impact of offering device financing options on churn reduction?",
  "How would simplifying call centre menus improve NPS?",
  "What's the expected uptake of an AI chatbot?",
  "Which customer journeys cause the most drop-offs in the app purchase process?",
  "How would expanding 5G coverage in rural areas affect customer sentiment?",
  "What's the trade-off between charging for premium customer service lines and maintaining trust?",
  "How do network outages impact likelihood to switch providers?",
  "Review this new 5G campaign copy — is it too technical for a general audience?",
  "How could we rewrite FAQs on roaming charges to make them more customer friendly?",
  "Evaluate this social media ad: does it connect with customers' priorities?"
];

const ChatInterface: React.FC<ChatInterfaceProps> = ({ sessionId }) => {
  const [messages, setMessages] = useState<ChatMessage[]>([
    {
      role: 'assistant',
      content: `Hello! I'm your Customer Coach. I'm here to help you become more customer-obsessed by providing data-driven insights and recommendations.

I can help you with:
- Analyzing customer data and identifying trends
- Developing customer-centric strategies
- Resolving customer issues with strategic solutions
- Understanding our customer segments (Tech-Savvy Innovators, Mainstream Consumers, Tech-hesitant Traditionalists)
- Training and best practices for customer obsession

What would you like to explore today?`,
      timestamp: new Date().toISOString(),
    },
  ]);

  const [inputMessage, setInputMessage] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [currentSessionId, setCurrentSessionId] = useState(sessionId || '');
  const [sources, setSources] = useState<string[]>([]); // Fix: Change to string[] instead of ChatResponse['sources']
  const [error, setError] = useState<string | null>(null);
  const [isAutoQuestioning, setIsAutoQuestioning] = useState(false);
  const [currentQuestionIndex, setCurrentQuestionIndex] = useState(0);

  const messagesEndRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  // Auto-questioning effect
  useEffect(() => {
    if (isAutoQuestioning && currentQuestionIndex < PREDEFINED_QUESTIONS.length && !isLoading) {
      const timer = setTimeout(() => {
        askNextQuestion();
      }, 1000); // 1 second delay between questions

      return () => clearTimeout(timer);
    }
  }, [isAutoQuestioning, currentQuestionIndex, isLoading]);

  const askNextQuestion = async () => {
    if (currentQuestionIndex >= PREDEFINED_QUESTIONS.length) {
      // All questions completed
      setIsAutoQuestioning(false);
      setCurrentQuestionIndex(0);

      const completionMessage: ChatMessage = {
        role: 'assistant',
        content: `🎉 **All 20 questions completed!**

Thank you for going through this comprehensive customer insights analysis. These questions covered key areas including:
- Customer satisfaction and loyalty
- Pricing and service impacts
- Technology adoption
- Communication effectiveness
- Operational changes

You can now continue with regular conversations or run the 20 questions again anytime.`,
        timestamp: new Date().toISOString(),
      };

      setMessages(prev => [...prev, completionMessage]);
      return;
    }

    const question = PREDEFINED_QUESTIONS[currentQuestionIndex];

    // Add user question to messages
    const userMessage: ChatMessage = {
      role: 'user',
      content: question,
      timestamp: new Date().toISOString(),
    };

    setMessages(prev => [...prev, userMessage]);
    setIsLoading(true);
    setError(null);

    try {
      // Fix: Use the correct API call format
      const uniqueSessionId = `question_${currentQuestionIndex}_${Date.now()}`;
      const response = await chatService.sendMessage(question, uniqueSessionId);

      const assistantMessage: ChatMessage = {
        role: 'assistant',
        content: response.message, // Fix: Use response.message instead of response.response
        timestamp: new Date().toISOString(),
        metadata: response.metadata,
      };

      setMessages(prev => [...prev, assistantMessage]);
      setSources(response.metadata?.source_files || []); // Fix: Use metadata source files
      setCurrentQuestionIndex(prev => prev + 1);

      // Log RAG success for automated questions
      console.log(`✅ Question ${currentQuestionIndex + 1} RAG Response:`, {
        ragPerformed: response.metadata?.rag_performed,
        documentsRetrieved: response.metadata?.documents_retrieved,
        responseLength: response.message.length
      });

    } catch (err) {
      console.error('❌ Auto-question error:', err);
      setError('Sorry, I encountered an error. Stopping automated questions.');
      setIsAutoQuestioning(false);
      setCurrentQuestionIndex(0);
    } finally {
      setIsLoading(false);
    }
  };

  const handleSendMessage = async () => {
    if (!inputMessage.trim() || isLoading || isAutoQuestioning) return;

    const userMessage: ChatMessage = {
      role: 'user',
      content: inputMessage,
      timestamp: new Date().toISOString(),
    };

    setMessages(prev => [...prev, userMessage]);
    setInputMessage('');
    setIsLoading(true);
    setError(null);

    try {
      // Fix: Call chatService.sendMessage with correct parameters
      const response = await chatService.sendMessage(inputMessage, currentSessionId);

      const assistantMessage: ChatMessage = {
        role: 'assistant',
        content: response.message, // Fix: Use response.message instead of response.response
        timestamp: new Date().toISOString(),
        metadata: response.metadata, // Add RAG metadata
      };

      setMessages(prev => [...prev, assistantMessage]);
      setSources(response.metadata?.source_files || []); // Fix: Use metadata source files
      setCurrentSessionId(response.session_id);

      // Log RAG success for debugging
      console.log('✅ RAG Response received:', {
        ragPerformed: response.metadata?.rag_performed,
        documentsRetrieved: response.metadata?.documents_retrieved,
        responseLength: response.message.length
      });

    } catch (err) {
      console.error('❌ Chat error:', err);
      setError(`Sorry, I encountered an error: ${err}`);
    } finally {
      setIsLoading(false);
    }
  };

  const handleKeyPress = (event: React.KeyboardEvent) => {
    if (event.key === 'Enter' && !event.shiftKey && !isAutoQuestioning) {
      event.preventDefault();
      handleSendMessage();
    }
  };

  const formatTimestamp = (timestamp: string) => {
    return new Date(timestamp).toLocaleTimeString([], {
      hour: '2-digit',
      minute: '2-digit'
    });
  };

  const handleStart20Questions = () => {
    setIsAutoQuestioning(true);
    setCurrentQuestionIndex(0);
    setError(null);

    // Add intro message
    const introMessage: ChatMessage = {
      role: 'assistant',
      content: `🚀 **Starting 20 Questions Mode**

I'm about to ask you 20 strategic customer-focused questions that will help analyze various aspects of customer satisfaction, loyalty, and business impact.

Each question will be processed using our RAG system with Google Cloud Platform resources to provide you with data-driven insights.

The chat will be disabled during this process to ensure uninterrupted analysis. Let's begin!`,
      timestamp: new Date().toISOString(),
    };

    setMessages(prev => [...prev, introMessage]);
  };

  const handleStop20Questions = () => {
    setIsAutoQuestioning(false);
    setCurrentQuestionIndex(0);

    const stopMessage: ChatMessage = {
      role: 'assistant',
      content: `⏹️ **20 Questions Mode Stopped**

You stopped the automated questioning at question ${currentQuestionIndex + 1} of 20.

You can resume regular conversations now or restart the 20 questions anytime.`,
      timestamp: new Date().toISOString(),
    };

    setMessages(prev => [...prev, stopMessage]);
  };

  return (
    <Box sx={{ height: '100vh', display: 'flex', flexDirection: 'column' }}>
      {/* Header */}
      <Paper elevation={2} sx={{ p: 2, borderRadius: 0 }}>
        <Typography variant="h5" component="h1" color="primary">
          Customer Coach
        </Typography>
        <Typography variant="body2" color="text.secondary">
          Your AI-powered customer obsession advisor
        </Typography>
      </Paper>

      {/* Messages Area */}
      <Box sx={{ flex: 1, overflow: 'auto', p: 2, backgroundColor: '#f5f5f5' }}>
        <List sx={{ maxWidth: '800px', mx: 'auto' }}>
          {messages.map((message, index) => (
            <ListItem
              key={index}
              sx={{
                display: 'flex',
                justifyContent: message.role === 'user' ? 'flex-end' : 'flex-start',
                mb: 2,
              }}
            >
              <Box
                sx={{
                  display: 'flex',
                  alignItems: 'flex-start',
                  maxWidth: '70%',
                  flexDirection: message.role === 'user' ? 'row-reverse' : 'row',
                }}
              >
                <Avatar
                  sx={{
                    bgcolor: message.role === 'user' ? 'primary.main' : 'secondary.main',
                    mx: 1,
                  }}
                >
                  {message.role === 'user' ? <PersonIcon /> : <BotIcon />}
                </Avatar>

                <Paper
                  elevation={1}
                  sx={{
                    p: 2,
                    backgroundColor: message.role === 'user' ? 'primary.light' : 'white',
                    color: message.role === 'user' ? 'white' : 'text.primary',
                  }}
                >
                  <ReactMarkdown components={markdownComponents}>{message.content}</ReactMarkdown>
                  {message.timestamp && (
                    <Typography variant="caption" sx={{ opacity: 0.7, mt: 1, display: 'block' }}>
                      {formatTimestamp(message.timestamp)}
                    </Typography>
                  )}
                </Paper>
              </Box>
            </ListItem>
          ))}

          {isLoading && (
            <ListItem sx={{ justifyContent: 'flex-start' }}>
              <Box sx={{ display: 'flex', alignItems: 'center' }}>
                <Avatar sx={{ bgcolor: 'secondary.main', mr: 1 }}>
                  <BotIcon />
                </Avatar>
                <Paper elevation={1} sx={{ p: 2 }}>
                  <CircularProgress size={20} />
                  <Typography variant="body2" sx={{ ml: 1, display: 'inline' }}>
                    Thinking...
                  </Typography>
                </Paper>
              </Box>
            </ListItem>
          )}
        </List>

        <div ref={messagesEndRef} />
      </Box>

      {/* Sources Section */}
      {sources && sources.length > 0 && (
        <Box sx={{ p: 2, borderTop: 1, borderColor: 'divider' }}>
          <Accordion>
            <AccordionSummary expandIcon={<ExpandMoreIcon />}>
              <Typography variant="subtitle2">
                Sources ({sources.length})
              </Typography>
            </AccordionSummary>
            <AccordionDetails>
              <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 1 }}>
                {sources.map((source, index) => (
                  <Chip
                    key={index}
                    label={source || `Source ${index + 1}`} // Fix: source is now a string, not an object
                    variant="outlined"
                    size="small"
                  />
                ))}
              </Box>
            </AccordionDetails>
          </Accordion>
        </Box>
      )}

      {/* Error Alert */}
      {error && (
        <Alert severity="error" onClose={() => setError(null)} sx={{ m: 2 }}>
          {error}
        </Alert>
      )}

      {/* Input Area */}
      <Paper elevation={3} sx={{ p: 2, borderRadius: 0 }}>
        <Box sx={{ display: 'flex', gap: 1, maxWidth: '800px', mx: 'auto' }}>
          <TextField
            ref={inputRef}
            fullWidth
            multiline
            maxRows={4}
            value={inputMessage}
            onChange={(e) => setInputMessage(e.target.value)}
            onKeyPress={handleKeyPress}
            placeholder={
              isAutoQuestioning
                ? "Chat disabled during 20 questions mode..."
                : "Ask me about customer insights, strategies, or anything related to customer obsession..."
            }
            disabled={isLoading || isAutoQuestioning}
            variant="outlined"
          />
          <Button
            variant="contained"
            onClick={handleSendMessage}
            disabled={!inputMessage.trim() || isLoading || isAutoQuestioning}
            sx={{ minWidth: 'auto', px: 3 }}
          >
            <SendIcon />
          </Button>
          <Button
            variant="outlined"
            onClick={handleStart20Questions}
            disabled={isLoading || isAutoQuestioning}
            sx={{ minWidth: 'auto', px: 2 }}
            startIcon={<QuizIcon />}
          >
            Ask 20 Questions
          </Button>
        </Box>
      </Paper>

      {/* 20 Questions Progress Bar */}
      {isAutoQuestioning && (
        <Paper elevation={2} sx={{ p: 2, borderRadius: 0 }}>
          <Box sx={{ maxWidth: '800px', mx: 'auto' }}>
            <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 1 }}>
              <Typography variant="subtitle2" color="primary">
                🤖 Automated Questioning in Progress
              </Typography>
              <Typography variant="body2" color="text.secondary">
                Question {currentQuestionIndex + 1} of {PREDEFINED_QUESTIONS.length}
              </Typography>
            </Box>
            <LinearProgress
              variant="determinate"
              value={((currentQuestionIndex + 1) / PREDEFINED_QUESTIONS.length) * 100}
              sx={{ mb: 2, height: 8, borderRadius: 4 }}
            />
            <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <Typography variant="caption" color="text.secondary">
                Chat is disabled during automated questioning
              </Typography>
              <Button
                variant="outlined"
                size="small"
                onClick={handleStop20Questions}
                startIcon={<StopIcon />}
                color="error"
              >
                Stop Questions
              </Button>
            </Box>
          </Box>
        </Paper>
      )}
    </Box>
  );
};

export default ChatInterface;
