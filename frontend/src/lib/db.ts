import Dexie, { Table } from 'dexie';

export enum TaskStatus {
  INBOX = 'INBOX',
  NEXT = 'NEXT',
  SCHEDULED = 'SCHEDULED',
  WAITING = 'WAITING',
  SOMEDAY = 'SOMEDAY',
  DONE = 'DONE'
}

export enum EnergyLevel {
  LOW = 'LOW',
  MED = 'MED',
  HIGH = 'HIGH'
}

export enum EventKind {
  PERSONAL = 'PERSONAL',
  WORK = 'WORK',
  OTHER = 'OTHER'
}

export enum BlockSource {
  TASK = 'TASK',
  HABIT = 'HABIT',
  MANUAL = 'MANUAL'
}

export enum CheckInType {
  MORNING = 'MORNING',
  EVENING = 'EVENING',
  WEEKLY = 'WEEKLY'
}

export enum OperationSource {
  USER_UI = 'USER_UI',
  ASSISTANT = 'ASSISTANT'
}

export enum OperationType {
  UPSERT_TASK = 'UPSERT_TASK',
  DELETE_TASK = 'DELETE_TASK',
  UPSERT_PROJECT = 'UPSERT_PROJECT',
  DELETE_PROJECT = 'DELETE_PROJECT',
  UPSERT_GOAL = 'UPSERT_GOAL',
  DELETE_GOAL = 'DELETE_GOAL',
  UPSERT_HABIT = 'UPSERT_HABIT',
  DELETE_HABIT = 'DELETE_HABIT',
  UPSERT_EVENT = 'UPSERT_EVENT',
  DELETE_EVENT = 'DELETE_EVENT',
  UPSERT_BLOCK = 'UPSERT_BLOCK',
  DELETE_BLOCK = 'DELETE_BLOCK',
  UPDATE_PROFILE = 'UPDATE_PROFILE'
}

export interface BaseEntity {
  id: string;
  created_at: string;
  updated_at: string;
  deleted_at?: string;
  rev: number;
}

export interface Task extends BaseEntity {
  title: string;
  notes: string;
  status: TaskStatus;
  project_id?: string;
  goal_id?: string;
  habit_id?: string;
  tags: string[];
  priority: number; // 0-3
  estimate_minutes?: number;
  due_date?: string;
  due_window?: {
    start: string;
    end: string;
  };
  energy?: EnergyLevel;
  last_scheduled_block_id?: string;
}

export interface Project extends BaseEntity {
  name: string;
  color?: string;
  sort_order: number;
}

export interface Goal extends BaseEntity {
  name: string;
  description: string;
  time_horizon?: 'WEEK' | 'MONTH' | 'QUARTER' | 'YEAR';
  metric?: {
    type: 'BINARY' | 'NUMBER' | 'MILESTONES';
    target?: number;
    unit?: string;
  };
  active: boolean;
}

export interface Habit extends BaseEntity {
  name: string;
  goal_id?: string;
  schedule: {
    type: 'DAILY' | 'N_PER_WEEK' | 'DAYS_OF_WEEK';
    n?: number;
    days?: number[];
  };
  default_estimate_minutes?: number;
  preferred_time_windows?: Array<{
    start_time: string;
    end_time: string;
  }>;
  tracking: {
    mode: 'CHECKOFF' | 'DURATION';
    unit?: string;
  };
}

export interface Event extends BaseEntity {
  title: string;
  notes: string;
  start: string;
  end: string;
  kind: EventKind;
  locked: boolean;
}

export interface ScheduledBlock extends BaseEntity {
  title: string;
  start: string;
  end: string;
  source: BlockSource;
  task_id?: string;
  habit_id?: string;
  locked: boolean;
  completed_at?: string;
}

export interface CheckIn extends BaseEntity {
  type: CheckInType;
  scheduled_for: string;
  completed_at?: string;
  transcript: string;
  summary: string;
  extracted_updates: Operation[];
}

export interface UserProfile extends BaseEntity {
  timezone: string;
  work_hours: {
    weekdays: { start: string; end: string };
    weekend?: { start: string; end: string };
  };
  checkin_schedule: {
    morning?: string;
    evening?: string;
    weekly?: { day: number; time: string };
  };
  personal_facts: Array<{
    key: string;
    value: string;
    confidence: number;
    updated_at: string;
  }>;
  preferences: Record<string, any>;
}

export interface Operation {
  op_id: string;
  ts: string;
  source: OperationSource;
  type: OperationType;
  payload: any;
}

export interface SyncState {
  id: string;
  last_server_ack_ts?: string;
  device_id: string;
}

export interface PushSubscriptionInfo {
  id: string;
  device_id: string;
  subscription: PushSubscriptionJSON;
}

export interface ChatMessage {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  summary?: string;
  timestamp: string;
}

export class BasilDB extends Dexie {
  tasks!: Table<Task, string>;
  projects!: Table<Project, string>;
  goals!: Table<Goal, string>;
  habits!: Table<Habit, string>;
  events!: Table<Event, string>;
  blocks!: Table<ScheduledBlock, string>;
  checkins!: Table<CheckIn, string>;
  profile!: Table<UserProfile, string>;
  oplog!: Table<Operation, string>;
  syncState!: Table<SyncState, string>;
  pushSubscription!: Table<PushSubscriptionInfo, string>;
  chatMessages!: Table<ChatMessage, string>;

  constructor() {
    super('BasilDB');

    this.version(1).stores({
      tasks: 'id, status, project_id, goal_id, due_date, created_at, updated_at',
      projects: 'id, sort_order',
      goals: 'id, active',
      habits: 'id, goal_id',
      events: 'id, start, end',
      blocks: 'id, start, end, task_id, habit_id',
      checkins: 'id, type, scheduled_for, completed_at',
      profile: 'id',
      oplog: 'op_id, ts, source, type',
      syncState: 'id',
      pushSubscription: 'id, device_id'
    });

    // Add chatMessages table in version 2
    this.version(2).stores({
      tasks: 'id, status, project_id, goal_id, due_date, created_at, updated_at',
      projects: 'id, sort_order',
      goals: 'id, active',
      habits: 'id, goal_id',
      events: 'id, start, end',
      blocks: 'id, start, end, task_id, habit_id',
      checkins: 'id, type, scheduled_for, completed_at',
      profile: 'id',
      oplog: 'op_id, ts, source, type',
      syncState: 'id',
      pushSubscription: 'id, device_id',
      chatMessages: 'id, timestamp'
    });

    // Add created_at index to goals in version 3
    this.version(3).stores({
      tasks: 'id, status, project_id, goal_id, due_date, created_at, updated_at',
      projects: 'id, sort_order',
      goals: 'id, active, created_at',
      habits: 'id, goal_id',
      events: 'id, start, end',
      blocks: 'id, start, end, task_id, habit_id',
      checkins: 'id, type, scheduled_for, completed_at',
      profile: 'id',
      oplog: 'op_id, ts, source, type',
      syncState: 'id',
      pushSubscription: 'id, device_id',
      chatMessages: 'id, timestamp'
    });
  }
}

export const db = new BasilDB();

// Initialize default profile if needed
export async function initializeDefaultProfile() {
  const existing = await db.profile.count();
  if (existing === 0) {
    const profile: UserProfile = {
      id: 'default',
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString(),
      rev: 1,
      timezone: Intl.DateTimeFormat().resolvedOptions().timeZone,
      work_hours: {
        weekdays: { start: '09:00', end: '17:00' }
      },
      checkin_schedule: {},
      personal_facts: [],
      preferences: {}
    };
    await db.profile.add(profile);
  }

  // Initialize sync state
  const syncStateExists = await db.syncState.count();
  if (syncStateExists === 0) {
    await db.syncState.add({
      id: 'default',
      device_id: crypto.randomUUID()
    });
  }
}
