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
    const params: Record<string, string | number | boolean> = {
      page,
      limit,
    };
    
    const response = await api.get(
      ApiEndpoints.notifications.list,
      { params }
    );
    return response.data;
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
    const params: Record<string, string | number | boolean> = {
      page,
      limit,
    };
    
    const response = await api.get(
      ApiEndpoints.notifications.unread,
      { params }
    );
    return response.data;
  },

  getUnreadCount: async (): Promise<{ count: number }> => {
    const response = await api.get(
      ApiEndpoints.notifications.unreadCount
    );
    return response.data;
  },

  markNotificationAsRead: async (
    notificationId: string
  ): Promise<Notification> => {
    const response = await api.post(
      ApiEndpoints.notifications.markAsRead(notificationId)
    );
    return response.data;
  },

  markAllNotificationsAsRead: async (): Promise<{ success: boolean; count: number }> => {
    const response = await api.post(
      ApiEndpoints.notifications.markAllAsRead
    );
    return response.data;
  },

  // Notification Preferences methods
  getNotificationPreferences: async (): Promise<NotificationPreference[]> => {
    const response = await api.get(
      ApiEndpoints.notifications.preferences.list
    );
    return response.data;
  },

  getNotificationPreferenceByType: async (
    notificationType: string
  ): Promise<NotificationPreference> => {
    const response = await api.get(
      `${ApiEndpoints.notifications.preferences.getByType}${notificationType}`
    );
    return response.data;
  },

  updateNotificationPreference: async (
    preference: NotificationPreference
  ): Promise<NotificationPreference> => {
    const response = await api.post(
      ApiEndpoints.notifications.preferences.setPreference,
      preference
    );
    return response.data;
  },

  testNotification: async (
    notificationType: string,
    channel: string
  ): Promise<{ success: boolean; message: string }> => {
    const response = await api.post(
      ApiEndpoints.notifications.preferences.test,
      {
        notification_type: notificationType,
        channel
      }
    );
    return response.data;
  }
};

export default notificationService;