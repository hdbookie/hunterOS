# Agents Tab UI Structure and Data Requirements

## Overview
The Agents tab replaces the Goals tab and provides a unified interface for managing both system agents (goal-activated) and custom user-created agents.

## API Endpoints

### Core Endpoints
- **GET `/api/unified-agents/discover`** - Discover all available agents
- **GET `/api/unified-agents/my-agents`** - Get user's activated agents
- **POST `/api/unified-agents/activate/{agent_id}`** - Activate an agent
- **POST `/api/unified-agents/deactivate/{activation_id}`** - Deactivate an agent
- **POST `/api/unified-agents/create-custom`** - Create custom agent

### Frontend-Optimized Endpoints
- **GET `/api/agents-tab/dashboard`** - Get comprehensive dashboard data
- **GET `/api/agents-tab/quick-actions`** - Get contextual quick actions
- **GET `/api/agents-tab/recent-activity`** - Get recent agent executions
- **GET `/api/agents-tab/performance-insights`** - Get performance analytics
- **POST `/api/agents-tab/bulk-activate`** - Activate multiple agents

## UI Structure

### 1. Dashboard Overview Section
**Location**: Top of the Agents tab
**Data Source**: `GET /api/agents-tab/dashboard`

```typescript
interface DashboardSummary {
  total_active_agents: number;
  executions_today: number;
  avg_success_rate: number;
  available_agents_count: number;
}
```

**Components**:
- Summary cards showing key metrics
- Quick stats with trend indicators
- Status indicators for system health

### 2. Active Agents Section
**Location**: Main content area, left column
**Data Source**: `dashboard.active_agents`

```typescript
interface ActiveAgent {
  activation_id: string;
  agent_id: string;
  name: string;
  description: string;
  category: string;
  icon: string;
  is_custom: boolean;
  priority: number;
  activated_at: string;
  stats: {
    execution_count: number;
    last_executed_at: string | null;
    success_rate: number;
    executions_today: number;
    status: string;
  };
}
```

**Components**:
- Agent cards with status indicators
- Priority sorting and filtering
- Quick action buttons (deactivate, configure, view analytics)
- Execution stats and success rate displays

### 3. Available Agents Section
**Location**: Main content area, right column or separate tab
**Data Source**: `dashboard.available_agents`

```typescript
interface AvailableAgent {
  agent_id: string;
  name: string;
  description: string;
  category: string;
  icon: string;
  is_custom: boolean;
  goal_categories: string[];
  active_users: number;
}
```

**Components**:
- Agent discovery cards
- Category filtering
- Popularity indicators
- Quick activate buttons
- Preview descriptions

### 4. Categories Filter Section
**Location**: Sidebar or top filter bar
**Data Source**: `dashboard.categories`

```typescript
interface AgentCategory {
  name: string;
  display_name: string;
  total_agents: number;
  user_active_agents: number;
}
```

**Components**:
- Category chips with counts
- Multi-select filtering
- Show active/inactive status per category

### 5. Quick Actions Section
**Location**: Top right or floating action button
**Data Source**: `GET /api/agents-tab/quick-actions`

```typescript
interface QuickAction {
  type: 'optimize' | 'activate' | 'discover';
  title: string;
  description: string;
  icon: string;
  agent_id: string;
  priority: 'high' | 'medium' | 'low';
}
```

**Components**:
- Contextual action buttons
- Priority-based styling
- Quick execution capabilities

### 6. Recent Activity Section
**Location**: Bottom of page or separate tab
**Data Source**: `GET /api/agents-tab/recent-activity`

```typescript
interface RecentActivity {
  id: string;
  agent_name: string;
  agent_icon: string;
  category: string;
  task_description: string;
  status: string;
  execution_time_ms: number;
  started_at: string;
  completed_at: string | null;
  duration: number | null;
}
```

**Components**:
- Activity feed with timestamps
- Status indicators
- Execution time metrics
- Expandable details

### 7. Performance Insights Section
**Location**: Analytics tab or expandable section
**Data Source**: `GET /api/agents-tab/performance-insights`

```typescript
interface PerformanceInsights {
  period_days: number;
  summary_insights: Array<{
    type: 'success' | 'warning' | 'info';
    title: string;
    description: string;
    agents?: string[];
  }>;
  top_performers: PerformanceAgent[];
  needs_attention: PerformanceAgent[];
  total_agents_analyzed: number;
}

interface PerformanceAgent {
  name: string;
  icon: string;
  category: string;
  total_executions: number;
  success_rate: number;
  avg_execution_time: number;
  last_execution: string | null;
}
```

**Components**:
- Performance charts and graphs
- Agent ranking lists
- Optimization suggestions
- Trend analysis

## UI Layout Recommendations

### Main Layout Structure
```
┌─────────────────────────────────────────────────────────┐
│ Dashboard Summary Cards                                 │
│ [Active: 12] [Today: 45] [Success: 94.2%] [Available: 8]│
└─────────────────────────────────────────────────────────┘

┌─────────────────────┬───────────────┬─────────────────────┐
│ Categories Filter   │ Quick Actions │ View Options        │
│ □ Health (3/8)      │ [Optimize]    │ ○ Grid ● List      │
│ □ Productivity (2/5)│ [Discover]    │ Sort: Priority ▼    │
│ □ Custom (1/3)      │ [Activate]    │                     │
└─────────────────────┴───────────────┴─────────────────────┘

┌─────────────────────────────────────┬───────────────────────┐
│ My Active Agents                    │ Available Agents      │
│                                     │                       │
│ ┌─────────────────────────────────┐ │ ┌───────────────────┐ │
│ │ 💪 Fitness Coach      [HIGH]   │ │ │ 📊 Data Analyzer  │ │
│ │ Personal trainer & workout...  │ │ │ Advanced analytics│ │
│ │ ✅ 94% success • 12 today     │ │ │ 👥 2,341 users    │ │
│ │ [Configure] [Deactivate]       │ │ │ [Activate]        │ │
│ └─────────────────────────────────┘ │ └───────────────────┘ │
│                                     │                       │
│ ┌─────────────────────────────────┐ │ ┌───────────────────┐ │
│ │ 🌱 Wellness Coach     [MED]    │ │ │ 🎯 Goal Tracker   │ │
│ │ Holistic health advisor...      │ │ │ Smart goal mgmt   │ │
│ │ ✅ 87% success • 8 today       │ │ │ 👥 1,892 users    │ │
│ │ [Configure] [Deactivate]       │ │ │ [Activate]        │ │
│ └─────────────────────────────────┘ │ └───────────────────┘ │
└─────────────────────────────────────┴───────────────────────┘

┌─────────────────────────────────────────────────────────┐
│ Recent Activity                          [View All]     │
│ 💪 Fitness Coach • Workout plan generated • 2m ago     │
│ 🌱 Wellness Coach • Meal suggestions • 15m ago         │
│ 📅 Schedule Manager • Calendar optimized • 1h ago      │
└─────────────────────────────────────────────────────────┘
```

### Mobile Layout Adaptations
- Stack sections vertically
- Collapsible categories filter
- Swipeable agent cards
- Bottom sheet for quick actions
- Simplified performance metrics

## State Management Requirements

### React State Structure
```typescript
interface AgentsTabState {
  dashboard: DashboardData | null;
  loading: {
    dashboard: boolean;
    quickActions: boolean;
    recentActivity: boolean;
  };
  filters: {
    categories: string[];
    agentType: 'all' | 'system' | 'custom';
    status: 'all' | 'active' | 'inactive';
  };
  view: {
    mode: 'grid' | 'list';
    sortBy: 'priority' | 'name' | 'category' | 'lastUsed';
    sortOrder: 'asc' | 'desc';
  };
  selectedAgent: string | null;
  bulkSelection: string[];
}
```

### Data Fetching Strategy
1. **Initial Load**: Fetch dashboard data with loading states
2. **Polling**: Refresh quick actions and recent activity every 30 seconds
3. **Cache**: Cache available agents list for 5 minutes
4. **Optimistic Updates**: Update UI immediately for activation/deactivation
5. **Error Handling**: Fallback UI for network errors

## Integration Points

### Chat Integration
- Link to chat history for each agent
- Quick "Ask Agent" buttons
- Context sharing between tabs

### Goals System Integration
- Goal-based agent recommendations
- Automatic activation based on goal changes
- Progress tracking per goal category

### Calendar Integration
- Scheduled agent executions
- Performance timeline view
- Time-based insights

## Testing Requirements

### Unit Tests
- Component rendering with mock data
- State management actions
- API integration functions
- Filter and sort logic

### Integration Tests
- End-to-end agent activation flow
- Bulk operations
- Cross-tab data consistency
- Real-time updates

### Performance Tests
- Large agent list rendering
- Filter performance with 100+ agents
- Real-time update efficiency
- Mobile responsiveness

## Accessibility Considerations

### ARIA Labels
- Descriptive button labels
- Status announcements for screen readers
- Keyboard navigation support
- Focus management

### Visual Design
- High contrast mode support
- Scalable text and icons
- Clear status indicators
- Colorblind-friendly palette

## Future Enhancements

### Phase 2 Features
- Drag-and-drop agent ordering
- Custom agent creation wizard
- Advanced analytics dashboard
- Agent marketplace integration

### Phase 3 Features
- Agent collaboration workflows
- Multi-user agent sharing
- Advanced AI-powered recommendations
- Custom notification rules