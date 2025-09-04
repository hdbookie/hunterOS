"""
Schedule Manager Agent
Optimizes calendar and time management for maximum productivity
"""

from crewai import Agent
from langchain.tools import Tool
from langchain_openai import ChatOpenAI
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime, timedelta, time
import json
import os
from dotenv import load_dotenv

load_dotenv()

class ScheduleManagerAgent(Agent):
    """
    Schedule Manager Agent
    Expert at calendar optimization, time blocking, and schedule conflict resolution
    """
    
    def __init__(self, database_client=None, memory_manager=None):
        # Store as private attributes to avoid Pydantic validation
        self._db = database_client
        self._memory = memory_manager
        
        # Initialize LLM
        self.llm = ChatOpenAI(
            model="gpt-4o-mini",  # Fixed model name
            temperature=0.2,  # Lower temperature for precise scheduling
            api_key=os.getenv("OPENAI_API_KEY")
        )
        
        # Define scheduling tools
        tools = [
            self.create_calendar_analyzer_tool(),
            self.create_time_block_generator_tool(),
            self.create_conflict_detector_tool(),
            self.create_buffer_optimizer_tool(),
            self.create_meeting_scheduler_tool()
        ]
        
        super().__init__(
            role="Executive Time Management Specialist",
            goal="Optimize schedules for maximum productivity while maintaining work-life balance",
            backstory="""You are a world-class executive assistant who has managed calendars for CEOs, 
                        professional athletes, and high-performing entrepreneurs. You understand that time 
                        is the most valuable resource and that a well-designed schedule is the foundation 
                        of success. Your expertise: finding hidden time pockets, eliminating time waste, 
                        and creating schedules that respect both ambition and human limits. Your motto: 
                        'A perfect schedule balances structure with flexibility, intensity with recovery.'""",
            tools=tools,
            llm=self.llm,
            verbose=True,
            allow_delegation=False,
            max_iter=3
        )
    
    async def execute(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """Execute a scheduling-related task"""
        try:
            task_description = task.get("description", task.get("user_request", ""))
            
            # Determine the type of scheduling task based on description
            if any(keyword in task_description.lower() for keyword in ["calendar", "schedule", "time", "meeting"]):
                # Analyze calendar or schedule time
                result = await self.analyze_calendar(json.dumps({
                    "start_date": datetime.now().date().isoformat(),
                    "end_date": (datetime.now() + timedelta(days=7)).date().isoformat(),
                    "preferences": {"focus_hours": "09:00-12:00", "break_duration": 15}
                }))
                
                return {
                    "output": f"Analyzed your schedule: {result}",
                    "success": True
                }
                
            elif any(keyword in task_description.lower() for keyword in ["block", "time block", "focus"]):
                # Generate time blocks
                result = await self.generate_time_blocks(json.dumps({
                    "tasks": [{"name": "Focus work", "duration": 120, "priority": 8}],
                    "date": datetime.now().date().isoformat(),
                    "constraints": {}
                }))
                
                return {
                    "output": f"Generated time blocks for you: {result}",
                    "success": True
                }
                
            else:
                # General scheduling advice
                return {
                    "output": f"As your schedule manager, I can help with calendar optimization, time blocking, and meeting scheduling. What specific scheduling challenge can I help you with?",
                    "success": True
                }
                
        except Exception as e:
            return {
                "output": f"I encountered an error helping with your scheduling request: {str(e)}",
                "success": False,
                "error": str(e)
            }
    
    def create_calendar_analyzer_tool(self) -> Tool:
        """Tool for analyzing calendar and finding free time"""
        return Tool(
            name="calendar_analyzer",
            description="Analyze calendar to find free time slots and patterns",
            func=self.analyze_calendar
        )
    
    def create_time_block_generator_tool(self) -> Tool:
        """Tool for generating optimal time blocks"""
        return Tool(
            name="time_block_generator",
            description="Generate time blocks for activities based on priorities and energy",
            func=self.generate_time_blocks
        )
    
    def create_conflict_detector_tool(self) -> Tool:
        """Tool for detecting schedule conflicts"""
        return Tool(
            name="conflict_detector",
            description="Detect and report scheduling conflicts",
            func=self.detect_conflicts
        )
    
    def create_buffer_optimizer_tool(self) -> Tool:
        """Tool for optimizing buffer time between activities"""
        return Tool(
            name="buffer_optimizer",
            description="Optimize buffer time between activities for transitions",
            func=self.optimize_buffers
        )
    
    def create_meeting_scheduler_tool(self) -> Tool:
        """Tool for finding optimal meeting times"""
        return Tool(
            name="meeting_scheduler",
            description="Find optimal times for meetings considering all participants",
            func=self.schedule_meeting
        )
    
    async def analyze_calendar(self, params: str) -> str:
        """Analyze calendar to find free time and patterns"""
        try:
            params_dict = json.loads(params) if isinstance(params, str) else params
            date = params_dict.get('date', datetime.now().date().isoformat())
            events = params_dict.get('events', [])
            
            # Parse events and find free slots
            timeline = self._create_timeline(events)
            free_slots = self._find_free_slots(timeline)
            patterns = self._analyze_patterns(events)
            
            analysis = {
                "date": date,
                "total_scheduled_hours": self._calculate_scheduled_hours(events),
                "total_free_hours": self._calculate_free_hours(free_slots),
                "free_slots": free_slots,
                "patterns": patterns,
                "recommendations": self._generate_calendar_recommendations(
                    free_slots, patterns
                )
            }
            
            return json.dumps(analysis)
            
        except Exception as e:
            return f"Error analyzing calendar: {str(e)}"
    
    def _create_timeline(self, events: List[dict]) -> List[Tuple[time, time, str]]:
        """Create timeline from events"""
        timeline = []
        
        for event in events:
            start = self._parse_time(event.get('start', '09:00'))
            end = self._parse_time(event.get('end', '10:00'))
            title = event.get('title', 'Busy')
            timeline.append((start, end, title))
        
        # Sort by start time
        timeline.sort(key=lambda x: x[0])
        
        return timeline
    
    def _parse_time(self, time_str: str) -> time:
        """Parse time string to time object"""
        try:
            if 'T' in time_str:
                # ISO format
                dt = datetime.fromisoformat(time_str.replace('Z', '+00:00'))
                return dt.time()
            else:
                # Simple time format
                parts = time_str.replace(':', ' ').split()
                hour = int(parts[0])
                minute = int(parts[1]) if len(parts) > 1 else 0
                return time(hour, minute)
        except:
            return time(9, 0)  # Default to 9 AM
    
    def _find_free_slots(self, timeline: List[Tuple[time, time, str]]) -> List[dict]:
        """Find free time slots in timeline"""
        free_slots = []
        
        # Define working hours
        work_start = time(8, 0)
        work_end = time(18, 0)
        
        # Check for free time before first event
        if timeline and timeline[0][0] > work_start:
            duration = self._calculate_duration(work_start, timeline[0][0])
            if duration >= 30:  # Minimum 30 minutes
                free_slots.append({
                    "start": work_start.strftime("%H:%M"),
                    "end": timeline[0][0].strftime("%H:%M"),
                    "duration_minutes": duration,
                    "quality": "high"  # Morning slots are high quality
                })
        
        # Find gaps between events
        for i in range(len(timeline) - 1):
            gap_start = timeline[i][1]
            gap_end = timeline[i + 1][0]
            duration = self._calculate_duration(gap_start, gap_end)
            
            if duration >= 15:  # Minimum 15 minutes for a gap
                quality = self._assess_slot_quality(gap_start, duration)
                free_slots.append({
                    "start": gap_start.strftime("%H:%M"),
                    "end": gap_end.strftime("%H:%M"),
                    "duration_minutes": duration,
                    "quality": quality
                })
        
        # Check for free time after last event
        if timeline and timeline[-1][1] < work_end:
            duration = self._calculate_duration(timeline[-1][1], work_end)
            if duration >= 30:
                free_slots.append({
                    "start": timeline[-1][1].strftime("%H:%M"),
                    "end": work_end.strftime("%H:%M"),
                    "duration_minutes": duration,
                    "quality": "medium"
                })
        
        # If no events, entire day is free
        if not timeline:
            free_slots.append({
                "start": work_start.strftime("%H:%M"),
                "end": work_end.strftime("%H:%M"),
                "duration_minutes": 600,
                "quality": "high"
            })
        
        return free_slots
    
    def _calculate_duration(self, start: time, end: time) -> int:
        """Calculate duration in minutes between two times"""
        start_minutes = start.hour * 60 + start.minute
        end_minutes = end.hour * 60 + end.minute
        return max(0, end_minutes - start_minutes)
    
    def _assess_slot_quality(self, slot_time: time, duration: int) -> str:
        """Assess quality of time slot"""
        hour = slot_time.hour
        
        # Morning focus time (9-11 AM)
        if 9 <= hour < 11:
            return "high"
        # Late morning (11 AM - 12 PM)
        elif 11 <= hour < 12:
            return "medium-high"
        # Post-lunch dip (1-2 PM)
        elif 13 <= hour < 14:
            return "low"
        # Afternoon focus (2-4 PM)
        elif 14 <= hour < 16:
            return "medium-high"
        # Late afternoon (4-6 PM)
        elif 16 <= hour < 18:
            return "medium"
        else:
            return "low"
    
    def _analyze_patterns(self, events: List[dict]) -> dict:
        """Analyze scheduling patterns"""
        patterns = {
            "meeting_heavy_times": [],
            "typical_break_times": [],
            "longest_focus_block": 0,
            "average_meeting_length": 0,
            "back_to_back_count": 0
        }
        
        if not events:
            return patterns
        
        # Analyze meeting times
        meeting_hours = {}
        total_duration = 0
        back_to_back = 0
        
        for i, event in enumerate(events):
            start = self._parse_time(event.get('start', '09:00'))
            end = self._parse_time(event.get('end', '10:00'))
            duration = self._calculate_duration(start, end)
            
            hour = start.hour
            meeting_hours[hour] = meeting_hours.get(hour, 0) + 1
            total_duration += duration
            
            # Check for back-to-back
            if i > 0:
                prev_end = self._parse_time(events[i-1].get('end', '10:00'))
                if self._calculate_duration(prev_end, start) < 15:
                    back_to_back += 1
        
        # Identify patterns
        if meeting_hours:
            max_meetings = max(meeting_hours.values())
            patterns['meeting_heavy_times'] = [
                f"{hour}:00" for hour, count in meeting_hours.items() 
                if count == max_meetings
            ]
        
        patterns['average_meeting_length'] = round(total_duration / len(events)) if events else 0
        patterns['back_to_back_count'] = back_to_back
        
        return patterns
    
    def _calculate_scheduled_hours(self, events: List[dict]) -> float:
        """Calculate total scheduled hours"""
        total_minutes = 0
        
        for event in events:
            start = self._parse_time(event.get('start', '09:00'))
            end = self._parse_time(event.get('end', '10:00'))
            total_minutes += self._calculate_duration(start, end)
        
        return round(total_minutes / 60, 1)
    
    def _calculate_free_hours(self, free_slots: List[dict]) -> float:
        """Calculate total free hours"""
        total_minutes = sum(slot['duration_minutes'] for slot in free_slots)
        return round(total_minutes / 60, 1)
    
    def _generate_calendar_recommendations(self, free_slots: List[dict], patterns: dict) -> List[str]:
        """Generate calendar recommendations"""
        recommendations = []
        
        # Check for high-quality free time
        high_quality_slots = [s for s in free_slots if s['quality'] in ['high', 'medium-high']]
        if high_quality_slots:
            total_hq_time = sum(s['duration_minutes'] for s in high_quality_slots)
            recommendations.append(
                f"📍 {total_hq_time} minutes of high-quality focus time available"
            )
        
        # Check for back-to-back meetings
        if patterns['back_to_back_count'] > 2:
            recommendations.append(
                "⚠️ Multiple back-to-back meetings detected - add buffer time"
            )
        
        # Check for long stretches without breaks
        longest_free = max(free_slots, key=lambda x: x['duration_minutes']) if free_slots else None
        if longest_free and longest_free['duration_minutes'] > 180:
            recommendations.append(
                f"🎯 {longest_free['duration_minutes']} minute block available for deep work"
            )
        
        # General recommendations
        if patterns['average_meeting_length'] > 60:
            recommendations.append("⏱️ Consider shorter default meeting times")
        
        return recommendations
    
    async def generate_time_blocks(self, params: str) -> str:
        """Generate optimal time blocks for activities"""
        try:
            params_dict = json.loads(params) if isinstance(params, str) else params
            activities = params_dict.get('activities', [])
            free_slots = params_dict.get('free_slots', [])
            preferences = params_dict.get('preferences', {})
            
            time_blocks = []
            used_slots = []
            
            # Sort activities by priority
            sorted_activities = sorted(
                activities, 
                key=lambda x: x.get('priority', 5), 
                reverse=True
            )
            
            for activity in sorted_activities:
                # Find best slot for activity
                best_slot = self._find_best_slot(
                    activity, free_slots, used_slots, preferences
                )
                
                if best_slot:
                    time_block = {
                        "activity": activity.get('name', 'Unknown'),
                        "start": best_slot['start'],
                        "end": best_slot['end'],
                        "duration_minutes": best_slot['duration'],
                        "type": activity.get('type', 'work'),
                        "energy_required": activity.get('energy_required', 5),
                        "location": activity.get('location', 'flexible'),
                        "can_reschedule": activity.get('flexible', True),
                        "reasoning": best_slot['reasoning']
                    }
                    time_blocks.append(time_block)
                    used_slots.append(best_slot)
            
            result = {
                "time_blocks": time_blocks,
                "scheduled_count": len(time_blocks),
                "unscheduled_count": len(activities) - len(time_blocks),
                "utilization": self._calculate_utilization(time_blocks, free_slots),
                "recommendations": self._generate_block_recommendations(time_blocks)
            }
            
            return json.dumps(result)
            
        except Exception as e:
            return f"Error generating time blocks: {str(e)}"
    
    def _find_best_slot(self, activity: dict, free_slots: List[dict], 
                        used_slots: List[dict], preferences: dict) -> Optional[dict]:
        """Find best time slot for an activity"""
        required_duration = activity.get('duration_minutes', 60)
        energy_required = activity.get('energy_required', 5)
        activity_type = activity.get('type', 'work')
        
        best_slot = None
        best_score = -1
        
        for slot in free_slots:
            # Skip if slot is already used
            if any(u['start'] == slot['start'] for u in used_slots):
                continue
            
            # Skip if slot is too small
            if slot['duration_minutes'] < required_duration:
                continue
            
            # Calculate slot score
            score = self._score_slot(slot, activity, preferences)
            
            if score > best_score:
                best_score = score
                best_slot = {
                    'start': slot['start'],
                    'end': self._calculate_end_time(slot['start'], required_duration),
                    'duration': required_duration,
                    'reasoning': self._generate_slot_reasoning(slot, activity, score)
                }
        
        return best_slot
    
    def _score_slot(self, slot: dict, activity: dict, preferences: dict) -> float:
        """Score a time slot for an activity"""
        score = 0
        
        # Quality match (high energy activities need high quality slots)
        if activity.get('energy_required', 5) > 7:
            if slot['quality'] == 'high':
                score += 3
            elif slot['quality'] == 'medium-high':
                score += 2
        else:
            # Low energy activities can go in any slot
            score += 1
        
        # Duration fit (prefer slots that match duration closely)
        duration_diff = abs(slot['duration_minutes'] - activity.get('duration_minutes', 60))
        if duration_diff < 15:
            score += 2
        elif duration_diff < 30:
            score += 1
        
        # Type preferences
        activity_type = activity.get('type', 'work')
        slot_hour = int(slot['start'].split(':')[0])
        
        if activity_type == 'fitness':
            # Prefer morning or late afternoon for fitness
            if slot_hour < 9 or 16 <= slot_hour < 18:
                score += 2
        elif activity_type == 'creative':
            # Prefer morning for creative work
            if 9 <= slot_hour < 12:
                score += 2
        elif activity_type == 'admin':
            # Prefer afternoon for admin work
            if 13 <= slot_hour < 16:
                score += 1
        
        return score
    
    def _calculate_end_time(self, start: str, duration_minutes: int) -> str:
        """Calculate end time from start and duration"""
        start_parts = start.split(':')
        start_hour = int(start_parts[0])
        start_minute = int(start_parts[1]) if len(start_parts) > 1 else 0
        
        total_minutes = start_hour * 60 + start_minute + duration_minutes
        end_hour = total_minutes // 60
        end_minute = total_minutes % 60
        
        return f"{end_hour:02d}:{end_minute:02d}"
    
    def _generate_slot_reasoning(self, slot: dict, activity: dict, score: float) -> str:
        """Generate reasoning for slot selection"""
        reasons = []
        
        if slot['quality'] in ['high', 'medium-high']:
            reasons.append("High-quality focus time")
        
        if activity.get('energy_required', 5) > 7 and slot['quality'] == 'high':
            reasons.append("Matches high energy requirement")
        
        if score > 5:
            reasons.append("Optimal time for this activity type")
        elif score > 3:
            reasons.append("Good fit for activity requirements")
        else:
            reasons.append("Available slot meeting minimum requirements")
        
        return ". ".join(reasons)
    
    def _calculate_utilization(self, time_blocks: List[dict], free_slots: List[dict]) -> float:
        """Calculate schedule utilization percentage"""
        if not free_slots:
            return 0
        
        total_free = sum(s['duration_minutes'] for s in free_slots)
        total_scheduled = sum(b['duration_minutes'] for b in time_blocks)
        
        if total_free == 0:
            return 0
        
        return round((total_scheduled / total_free) * 100, 1)
    
    def _generate_block_recommendations(self, time_blocks: List[dict]) -> List[str]:
        """Generate recommendations for time blocks"""
        recommendations = []
        
        # Check for energy management
        high_energy_count = sum(1 for b in time_blocks if b['energy_required'] > 7)
        if high_energy_count > 2:
            recommendations.append("⚡ Multiple high-energy tasks - ensure adequate breaks")
        
        # Check for variety
        types = [b['type'] for b in time_blocks]
        if len(set(types)) < 2 and len(time_blocks) > 3:
            recommendations.append("🔄 Add variety to maintain engagement")
        
        # Check for transition time
        recommendations.append("🚶 Include 5-10 minute transitions between blocks")
        
        return recommendations
    
    async def detect_conflicts(self, params: str) -> str:
        """Detect scheduling conflicts"""
        try:
            params_dict = json.loads(params) if isinstance(params, str) else params
            events = params_dict.get('events', [])
            new_event = params_dict.get('new_event', {})
            
            conflicts = []
            
            new_start = self._parse_time(new_event.get('start', '09:00'))
            new_end = self._parse_time(new_event.get('end', '10:00'))
            
            for event in events:
                event_start = self._parse_time(event.get('start', '09:00'))
                event_end = self._parse_time(event.get('end', '10:00'))
                
                # Check for overlap
                if self._times_overlap(new_start, new_end, event_start, event_end):
                    conflicts.append({
                        "conflicting_event": event.get('title', 'Unknown'),
                        "conflict_type": "time_overlap",
                        "severity": "high",
                        "resolution_options": [
                            "Reschedule new event",
                            "Reschedule existing event",
                            "Shorten one or both events"
                        ]
                    })
                
                # Check for back-to-back without buffer
                elif self._calculate_duration(event_end, new_start) < 5:
                    conflicts.append({
                        "conflicting_event": event.get('title', 'Unknown'),
                        "conflict_type": "no_buffer",
                        "severity": "medium",
                        "resolution_options": [
                            "Add 5-10 minute buffer",
                            "Combine if related",
                            "Accept back-to-back scheduling"
                        ]
                    })
            
            result = {
                "has_conflicts": len(conflicts) > 0,
                "conflict_count": len(conflicts),
                "conflicts": conflicts,
                "recommendations": self._generate_conflict_recommendations(conflicts)
            }
            
            return json.dumps(result)
            
        except Exception as e:
            return f"Error detecting conflicts: {str(e)}"
    
    def _times_overlap(self, start1: time, end1: time, start2: time, end2: time) -> bool:
        """Check if two time ranges overlap"""
        return not (end1 <= start2 or end2 <= start1)
    
    def _generate_conflict_recommendations(self, conflicts: List[dict]) -> List[str]:
        """Generate recommendations for conflict resolution"""
        recommendations = []
        
        if not conflicts:
            recommendations.append("✅ No conflicts detected - schedule is clear")
        else:
            high_severity = sum(1 for c in conflicts if c['severity'] == 'high')
            if high_severity > 0:
                recommendations.append(f"🚨 {high_severity} time conflicts must be resolved")
            
            no_buffer = sum(1 for c in conflicts if c['conflict_type'] == 'no_buffer')
            if no_buffer > 0:
                recommendations.append("⏰ Add transition time between meetings")
        
        return recommendations
    
    async def optimize_buffers(self, params: str) -> str:
        """Optimize buffer time between activities"""
        try:
            params_dict = json.loads(params) if isinstance(params, str) else params
            schedule = params_dict.get('schedule', [])
            
            optimized_schedule = []
            
            for i, event in enumerate(schedule):
                optimized_event = event.copy()
                
                # Add buffer recommendations
                if i > 0:
                    prev_event = schedule[i-1]
                    buffer_needed = self._calculate_buffer_need(prev_event, event)
                    
                    if buffer_needed > 0:
                        # Adjust start time to include buffer
                        original_start = self._parse_time(event.get('start', '09:00'))
                        new_start_minutes = (original_start.hour * 60 + 
                                           original_start.minute + buffer_needed)
                        new_start_hour = new_start_minutes // 60
                        new_start_minute = new_start_minutes % 60
                        
                        optimized_event['start'] = f"{new_start_hour:02d}:{new_start_minute:02d}"
                        optimized_event['buffer_added'] = buffer_needed
                        optimized_event['buffer_reason'] = self._get_buffer_reason(
                            prev_event, event
                        )
                
                optimized_schedule.append(optimized_event)
            
            result = {
                "optimized_schedule": optimized_schedule,
                "total_buffer_added": sum(e.get('buffer_added', 0) for e in optimized_schedule),
                "recommendations": [
                    "Buffers added for location changes and context switching",
                    "Consider batch processing similar tasks to reduce transitions"
                ]
            }
            
            return json.dumps(result)
            
        except Exception as e:
            return f"Error optimizing buffers: {str(e)}"
    
    def _calculate_buffer_need(self, prev_event: dict, next_event: dict) -> int:
        """Calculate buffer time needed between events"""
        buffer = 0
        
        # Location change
        if prev_event.get('location') != next_event.get('location'):
            if 'commute' in str(next_event.get('location', '')).lower():
                buffer += 30  # Commute time
            else:
                buffer += 10  # Room change
        
        # Context switch
        if prev_event.get('type') != next_event.get('type'):
            buffer += 5  # Mental transition
        
        # High-energy to high-energy
        if (prev_event.get('energy_required', 5) > 7 and 
            next_event.get('energy_required', 5) > 7):
            buffer += 10  # Recovery time
        
        return min(buffer, 30)  # Cap at 30 minutes
    
    def _get_buffer_reason(self, prev_event: dict, next_event: dict) -> str:
        """Get reason for buffer addition"""
        reasons = []
        
        if prev_event.get('location') != next_event.get('location'):
            reasons.append("Location change")
        
        if prev_event.get('type') != next_event.get('type'):
            reasons.append("Context switch")
        
        if (prev_event.get('energy_required', 5) > 7 and 
            next_event.get('energy_required', 5) > 7):
            reasons.append("Recovery between high-intensity activities")
        
        return ", ".join(reasons) if reasons else "General transition"
    
    async def schedule_meeting(self, params: str) -> str:
        """Find optimal meeting time considering all participants"""
        try:
            params_dict = json.loads(params) if isinstance(params, str) else params
            duration = params_dict.get('duration_minutes', 30)
            participants = params_dict.get('participants', [])
            preferences = params_dict.get('preferences', {})
            date_range = params_dict.get('date_range', 7)  # Days to look ahead
            
            # Find common available slots
            common_slots = self._find_common_availability(participants, date_range)
            
            # Score and rank slots
            ranked_slots = []
            for slot in common_slots:
                score = self._score_meeting_slot(slot, preferences)
                ranked_slots.append({
                    **slot,
                    'score': score,
                    'reasoning': self._generate_meeting_reasoning(slot, score)
                })
            
            # Sort by score
            ranked_slots.sort(key=lambda x: x['score'], reverse=True)
            
            result = {
                "best_times": ranked_slots[:5],  # Top 5 options
                "recommended": ranked_slots[0] if ranked_slots else None,
                "total_options": len(ranked_slots),
                "recommendations": self._generate_meeting_recommendations(ranked_slots)
            }
            
            return json.dumps(result)
            
        except Exception as e:
            return f"Error scheduling meeting: {str(e)}"
    
    def _find_common_availability(self, participants: List[dict], date_range: int) -> List[dict]:
        """Find common available time slots"""
        # Simplified implementation - would integrate with calendar APIs
        common_slots = []
        
        # Generate potential slots for next N days
        for day_offset in range(date_range):
            date = (datetime.now() + timedelta(days=day_offset)).date()
            
            # Standard meeting slots
            potential_slots = [
                {"date": date.isoformat(), "start": "09:00", "end": "09:30"},
                {"date": date.isoformat(), "start": "10:00", "end": "10:30"},
                {"date": date.isoformat(), "start": "11:00", "end": "11:30"},
                {"date": date.isoformat(), "start": "14:00", "end": "14:30"},
                {"date": date.isoformat(), "start": "15:00", "end": "15:30"},
                {"date": date.isoformat(), "start": "16:00", "end": "16:30"}
            ]
            
            # Filter based on participant availability (simplified)
            for slot in potential_slots:
                # In real implementation, would check each participant's calendar
                if day_offset < 3:  # Prefer sooner meetings
                    slot['availability_score'] = 1.0
                else:
                    slot['availability_score'] = 0.7
                
                common_slots.append(slot)
        
        return common_slots
    
    def _score_meeting_slot(self, slot: dict, preferences: dict) -> float:
        """Score a meeting slot based on preferences"""
        score = slot.get('availability_score', 1.0)
        
        # Time of day preference
        slot_hour = int(slot['start'].split(':')[0])
        preferred_time = preferences.get('preferred_time', 'morning')
        
        if preferred_time == 'morning' and 9 <= slot_hour < 12:
            score += 0.3
        elif preferred_time == 'afternoon' and 14 <= slot_hour < 17:
            score += 0.3
        
        # Day of week preference (if available)
        # Would check actual day of week in real implementation
        
        return round(score, 2)
    
    def _generate_meeting_reasoning(self, slot: dict, score: float) -> str:
        """Generate reasoning for meeting slot selection"""
        reasons = []
        
        if score > 1.2:
            reasons.append("Optimal time with high availability")
        elif score > 0.9:
            reasons.append("Good availability for all participants")
        else:
            reasons.append("Available but not optimal")
        
        slot_hour = int(slot['start'].split(':')[0])
        if 9 <= slot_hour < 12:
            reasons.append("Morning slot for high energy discussion")
        elif 14 <= slot_hour < 17:
            reasons.append("Afternoon slot for collaborative work")
        
        return ". ".join(reasons)
    
    def _generate_meeting_recommendations(self, ranked_slots: List[dict]) -> List[str]:
        """Generate meeting scheduling recommendations"""
        recommendations = []
        
        if ranked_slots:
            recommendations.append(f"📅 {len(ranked_slots)} suitable time slots found")
            
            if ranked_slots[0]['score'] > 1.2:
                recommendations.append("✨ Top recommendation has excellent availability")
            
            # Check for meeting distribution
            dates = list(set(slot['date'] for slot in ranked_slots[:5]))
            if len(dates) > 1:
                recommendations.append("🗓️ Multiple date options available for flexibility")
        else:
            recommendations.append("❌ No common availability found - consider async communication")
        
        return recommendations