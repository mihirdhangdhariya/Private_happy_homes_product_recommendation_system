// Dashboard Component for Happy Homes System
import React, { useState, useEffect } from 'react';
import {
  Grid,
  Card,
  CardContent,
  Typography,
  Box,
  Chip,
  List,
  ListItem,
  ListItemText,
  ListItemIcon,
  Button,
  IconButton,
  Badge,
  Alert,
  Skeleton
} from '@mui/material';
import {
  TrendingUp,
  Inventory,
  ShoppingCart,
  AttachMoney,
  Warning,
  Refresh,
  Festival,
  Star,
  ArrowUpward,
  ArrowDownward
} from '@mui/icons-material';
import { useQuery } from 'react-query';
import { motion } from 'framer-motion';
import toast from 'react-hot-toast';

// Components
import TrendingProducts from '../components/Dashboard/TrendingProducts';
import InventoryAlerts from '../components/Dashboard/InventoryAlerts';
import DashboardStats from '../components/Dashboard/DashboardStats';
import SalesChart from '../components/Analytics/SalesChart';

// Services
import { api } from '../services/api';
import { useSocket } from '../services/socket';

const DashboardPage = () => {
  const [selectedStore, setSelectedStore] = useState('all');
  const socket = useSocket();

  // Fetch dashboard data
  const { data: dashboardData, isLoading, refetch } = useQuery(
    ['dashboard', selectedStore],
    () => api.get('/analytics/dashboard', { params: { store_id: selectedStore === 'all' ? null : selectedStore } }),
    {
      refetchInterval: 5 * 60 * 1000, // Refetch every 5 minutes
      onError: (error) => {
        toast.error('Failed to load dashboard data');
      }
    }
  );

  // Fetch daily insights
  const { data: insights, isLoading: insightsLoading } = useQuery(
    'daily-insights',
    () => api.get('/analytics/daily-insights'),
    {
      refetchInterval: 30 * 60 * 1000, // Refetch every 30 minutes
    }
  );

  // Fetch trending recommendations
  const { data: trendingData, isLoading: trendingLoading } = useQuery(
    'trending-products',
    () => api.get('/products/recommendations?type=trending&limit=5'),
    {
      refetchInterval: 60 * 60 * 1000, // Refetch every hour
    }
  );

  // Socket event listeners for real-time updates
  useEffect(() => {
    if (socket) {
      // Listen for inventory updates
      socket.on('inventory_update', (data) => {
        toast.success(`Stock updated for ${data.product_name || 'product'}`);
        refetch();
      });

      // Listen for new recommendations
      socket.on('recommendations_update', (data) => {
        toast.info('New product recommendations available');
        refetch();
      });

      // Listen for alerts
      socket.on('alert', (alert) => {
        if (alert.severity === 'error') {
          toast.error(alert.message);
        } else if (alert.severity === 'warning') {
          toast.error(alert.message, { icon: '⚠️' });
        } else {
          toast.success(alert.message);
        }
      });

      // Join dashboard room for targeted updates
      socket.emit('join_room', { room: 'dashboard' });

      return () => {
        socket.off('inventory_update');
        socket.off('recommendations_update');
        socket.off('alert');
        socket.emit('leave_room', { room: 'dashboard' });
      };
    }
  }, [socket, refetch]);

  const handleRefresh = () => {
    refetch();
    toast.success('Dashboard refreshed');
  };

  const stats = dashboardData?.data?.summary || {};
  const reorderSuggestions = insights?.data?.reorder_suggestions || [];
  const stockAlerts = insights?.data?.stock_alerts || [];
  const festiveOpportunities = insights?.data?.festive_opportunities || [];

  return (
    <Box sx={{ flexGrow: 1, p: 3 }}>
      {/* Header */}
      <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 3 }}>
        <Typography variant="h4" component="h1" fontWeight="bold">
          Dashboard
        </Typography>
        <Box sx={{ display: 'flex', gap: 2, alignItems: 'center' }}>
          <Chip
            label={selectedStore === 'all' ? 'All Stores' : `Store ${selectedStore}`}
            color="primary"
            variant="outlined"
          />
          <IconButton onClick={handleRefresh} color="primary">
            <Refresh />
          </IconButton>
        </Box>
      </Box>

      {/* Alert Banner for Critical Issues */}
      {stockAlerts.length > 5 && (
        <Alert severity="warning" sx={{ mb: 3 }}>
          <strong>{stockAlerts.length} products</strong> are critically low on stock. 
          <Button size="small" sx={{ ml: 1 }}>
            View Details
          </Button>
        </Alert>
      )}

      {/* Stats Cards */}
      <DashboardStats 
        stats={stats} 
        isLoading={isLoading}
        selectedStore={selectedStore}
        onStoreChange={setSelectedStore}
      />

      {/* Main Content Grid */}
      <Grid container spacing={3} sx={{ mt: 2 }}>
        {/* Daily Reorder Suggestions */}
        <Grid item xs={12} md={6}>
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.5 }}
          >
            <Card sx={{ height: '400px', display: 'flex', flexDirection: 'column' }}>
              <CardContent sx={{ flexGrow: 1 }}>
                <Box sx={{ display: 'flex', alignItems: 'center', mb: 2 }}>
                  <ShoppingCart color="primary" sx={{ mr: 1 }} />
                  <Typography variant="h6" component="h2">
                    Products to Reorder Today
                  </Typography>
                  <Badge badgeContent={reorderSuggestions.length} color="error" sx={{ ml: 'auto' }} />
                </Box>

                {insightsLoading ? (
                  <Box>
                    {[1, 2, 3].map((i) => (
                      <Skeleton key={i} variant="rectangular" height={60} sx={{ mb: 1 }} />
                    ))}
                  </Box>
                ) : (
                  <List sx={{ maxHeight: 300, overflow: 'auto' }}>
                    {reorderSuggestions.map((item, index) => (
                      <ListItem
                        key={index}
                        sx={{
                          border: 1,
                          borderColor: 'divider',
                          borderRadius: 1,
                          mb: 1,
                          bgcolor: item.urgency === 'high' ? 'error.light' : 'background.paper'
                        }}
                      >
                        <ListItemIcon>
                          <Warning color={item.urgency === 'high' ? 'error' : 'warning'} />
                        </ListItemIcon>
                        <ListItemText
                          primary={item.product.name}
                          secondary={
                            <Box>
                              <Typography variant="body2">
                                Current Stock: {item.product.stock_quantity} | 
                                Suggested: {item.suggested_quantity} units
                              </Typography>
                              <Chip
                                label={item.urgency}
                                size="small"
                                color={item.urgency === 'high' ? 'error' : 'warning'}
                                sx={{ mt: 0.5 }}
                              />
                            </Box>
                          }
                        />
                        <Button variant="outlined" size="small">
                          Reorder
                        </Button>
                      </ListItem>
                    ))}
                  </List>
                )}
              </CardContent>
            </Card>
          </motion.div>
        </Grid>

        {/* Trending Products */}
        <Grid item xs={12} md={6}>
          <TrendingProducts 
            data={trendingData?.data?.recommendations || []}
            isLoading={trendingLoading}
          />
        </Grid>

        {/* Festive Opportunities */}
        <Grid item xs={12} md={6}>
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.5, delay: 0.1 }}
          >
            <Card sx={{ height: '350px' }}>
              <CardContent>
                <Box sx={{ display: 'flex', alignItems: 'center', mb: 2 }}>
                  <Festival color="secondary" sx={{ mr: 1 }} />
                  <Typography variant="h6" component="h2">
                    Festive Opportunities
                  </Typography>
                </Box>

                {festiveOpportunities.length === 0 ? (
                  <Typography variant="body2" color="text.secondary">
                    No upcoming festive opportunities
                  </Typography>
                ) : (
                  <List>
                    {festiveOpportunities.map((opportunity, index) => (
                      <ListItem key={index} sx={{ pl: 0 }}>
                        <ListItemIcon>
                          <Star color="secondary" />
                        </ListItemIcon>
                        <ListItemText
                          primary={opportunity.festival}
                          secondary={
                            <Box>
                              <Typography variant="body2">
                                Products: {opportunity.products.join(', ')}
                              </Typography>
                              <Chip
                                label={opportunity.urgency}
                                size="small"
                                color={opportunity.urgency === 'high' ? 'error' : 'info'}
                                sx={{ mt: 0.5 }}
                              />
                            </Box>
                          }
                        />
                      </ListItem>
                    ))}
                  </List>
                )}
              </CardContent>
            </Card>
          </motion.div>
        </Grid>

        {/* Inventory Alerts */}
        <Grid item xs={12} md={6}>
          <InventoryAlerts 
            alerts={stockAlerts}
            isLoading={insightsLoading}
          />
        </Grid>

        {/* Sales Trend Chart */}
        <Grid item xs={12}>
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.5, delay: 0.2 }}
          >
            <Card>
              <CardContent>
                <Typography variant="h6" component="h2" sx={{ mb: 2 }}>
                  Sales Trend (Last 30 Days)
                </Typography>
                <SalesChart 
                  data={dashboardData?.data?.sales_trend}
                  isLoading={isLoading}
                  height={300}
                />
              </CardContent>
            </Card>
          </motion.div>
        </Grid>
      </Grid>

      {/* Quick Actions */}
      <Box sx={{ mt: 3, display: 'flex', gap: 2, flexWrap: 'wrap' }}>
        <Button
          variant="contained"
          startIcon={<TrendingUp />}
          onClick={() => window.location.href = '/recommendations'}
        >
          View All Recommendations
        </Button>
        <Button
          variant="outlined"
          startIcon={<Inventory />}
          onClick={() => window.location.href = '/inventory'}
        >
          Manage Inventory
        </Button>
        <Button
          variant="outlined"
          startIcon={<AttachMoney />}
          onClick={() => window.location.href = '/analytics'}
        >
          View Analytics
        </Button>
      </Box>
    </Box>
  );
};

export default DashboardPage;