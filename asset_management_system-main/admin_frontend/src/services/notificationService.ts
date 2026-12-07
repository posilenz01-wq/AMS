// src/services/notificationService.ts

import api from './api';
import { ApiEndpoints } from './ApiUrls';

export interface NotificationPreference {
  id: string;
  user: string;
  notification_type: string;
  email_enabled: boolean;
  push_enabled: boolean;
  in_app_enabled: boolean;
}

export interface Notification {
  id: string;
  user: string;
  activity: string | null;
  title: string;
  message: string;
  entity_type: string;
  entity_id: string | null;
  is_read: boolean;
  created_at: string;
  expires_at: string | null;
}

const notificationService = {
  // Notification methods
  getNotifications: async (
    page = 1,
    limit = 20
  ): Promise<{
    total: number;
    page: number;
    limit: number;
    results: Notification[];
  }> => {
    // Temporarily disabled to prevent 404 errors
    // const params: Record<string, string | number | boolean> = {
    //   page,
    //   limit,
    // };
    
    // const response = await api.get(
    //   ApiEndpoints.notifications.list,
    //   { params }
    // );
    // return response.data;
    
    return {
      total: 0,
      page: page,
      limit: limit,
      results: []
    };
  },

  getUnreadNotifications: async (
    page = 1,
    limit = 20
  ): Promise<{
    total: number;
    page: number;
    limit: number;
    results: Notification[];
  }> => {
    // Temporarily disabled to prevent 404 errors
    // const params: Record<string, string | number | boolean> = {
    //   page,
    //   limit,
    // };
    
    // const response = await api.get(
    //   ApiEndpoints.notifications.unread,
    //   { params }
    // );
    // return response.data;
    
    return {
      total: 0,
      page: page,
      limit: limit,
      results: []
    };
  },

  getUnreadCount: async (): Promise<{ count: number }> => {
    // Temporarily disabled to prevent 404 errors
    // const response = await api.get(
    //   ApiEndpoints.notifications.unreadCount
    // );
    // return response.data;
    return { count: 0 };
  },

  markNotificationAsRead: async (
    notificationId: string
  ): Promise<Notification> => {
    // Temporarily disabled to prevent 404 errors
    // const response = await api.post(
    //   ApiEndpoints.notifications.markAsRead(notificationId)
    // );
    // return response.data;
    
    return {
      id: notificationId,
      user: '',
      activity: null,
      title: '',
      message: '',
      entity_type: '',
      entity_id: null,
      is_read: true,
      created_at: new Date().toISOString(),
      expires_at: null
    };
  },

  markAllNotificationsAsRead: async (): Promise<{ success: boolean; count: number }> => {
    // Temporarily disabled to prevent 404 errors
    // const response = await api.post(
    //   ApiEndpoints.notifications.markAllAsRead
    // );
    // return response.data;
    
    return { success: true, count: 0 };
  },

  // Notification Preferences methods
  getNotificationPreferences: async (): Promise<NotificationPreference[]> => {
    // Temporarily disabled to prevent 404 errors
    // const response = await api.get(
    //   ApiEndpoints.notifications.preferences.list
    // );
    // return response.data;
    
    return [];
  },

  getNotificationPreferenceByType: async (
    notificationType: string
  ): Promise<NotificationPreference> => {
    // Temporarily disabled to prevent 404 errors
    // const response = await api.get(
    //   `${ApiEndpoints.notifications.preferences.getByType}${notificationType}`
    // );
    // return response.data;
    
    return {
      id: '',
      user: '',
      notification_type: notificationType,
      email_enabled: false,
      push_enabled: false,
      in_app_enabled: false
    };
  },

  updateNotificationPreference: async (
    preference: NotificationPreference
  ): Promise<NotificationPreference> => {
    // Temporarily disabled to prevent 404 errors
    // const response = await api.post(
    //   ApiEndpoints.notifications.preferences.setPreference,
    //   preference
    // );
    // return response.data;
    
    return preference;
  },

  testNotification: async (
    notificationType: string,
    channel: string
  ): Promise<{ success: boolean; message: string }> => {
    // Temporarily disabled to prevent 404 errors
    // const response = await api.post(
    //   ApiEndpoints.notifications.preferences.test,
    //   {
    //     notification_type: notificationType,
    //     channel
    //   }
    // );
    // return response.data;
    
    return { success: true, message: 'Notification testing is temporarily disabled' };
  }
};

export default notificationService;