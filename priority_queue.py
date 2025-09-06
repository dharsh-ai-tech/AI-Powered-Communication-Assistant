import heapq
from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional
from datetime import datetime
import uuid
import json
import logging

@dataclass
class EmailTask:
    """Email task for priority queue processing"""
    priority: int
    timestamp: datetime
    email_id: str
    email_data: Dict
    task_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    status: str = "pending"  # pending, processing, completed, failed
    processing_attempts: int = 0
    max_attempts: int = 3
    
    def __lt__(self, other):
        # Lower numbers = higher priority
        if self.priority != other.priority:
            return self.priority < other.priority
        return self.timestamp < other.timestamp
    
    def to_dict(self) -> Dict:
        """Convert task to dictionary for serialization"""
        return {
            "task_id": self.task_id,
            "priority": self.priority,
            "timestamp": self.timestamp.isoformat(),
            "email_id": self.email_id,
            "email_data": self.email_data,
            "status": self.status,
            "processing_attempts": self.processing_attempts,
            "max_attempts": self.max_attempts
        }
    
    @classmethod
    def from_dict(cls, data: Dict) -> 'EmailTask':
        """Create task from dictionary"""
        return cls(
            priority=data["priority"],
            timestamp=datetime.fromisoformat(data["timestamp"]),
            email_id=data["email_id"],
            email_data=data["email_data"],
            task_id=data["task_id"],
            status=data["status"],
            processing_attempts=data["processing_attempts"],
            max_attempts=data["max_attempts"]
        )

class EmailPriorityQueue:
    """Priority queue system for email processing"""
    
    def __init__(self, persistence_file: Optional[str] = None):
        self.queue: List[EmailTask] = []
        self.task_registry: Dict[str, EmailTask] = {}
        self.completed_tasks: List[EmailTask] = []
        self.failed_tasks: List[EmailTask] = []
        self.persistence_file = persistence_file
        self.logger = logging.getLogger(__name__)
        
        # Priority mapping
        self.priority_mapping = {
            "urgent": 1,
            "critical": 1,
            "high": 2,
            "medium": 3, 
            "normal": 3,
            "low": 4,
            "lowest": 5
        }
        
        # Load persisted data if available
        if self.persistence_file:
            self.load_from_file()
    
    def add_email(self, email_data: Dict, priority: str = "normal") -> str:
        """Add email to priority queue"""
        try:
            priority_score = self.priority_mapping.get(priority.lower(), 3)
            
            # Check for duplicates
            email_id = email_data.get("id")
            if self.is_duplicate(email_id):
                self.logger.warning(f"Duplicate email detected: {email_id}")
                return None
            
            task = EmailTask(
                priority=priority_score,
                timestamp=datetime.now(),
                email_id=email_id,
                email_data=email_data
            )
            
            heapq.heappush(self.queue, task)
            self.task_registry[task.task_id] = task
            
            self.logger.info(f"Added email to queue: {task.task_id} (priority: {priority})")
            
            # Persist if enabled
            if self.persistence_file:
                self.save_to_file()
            
            return task.task_id
        
        except Exception as e:
            self.logger.error(f"Error adding email to queue: {e}")
            return None
    
    def get_next_email(self) -> Optional[EmailTask]:
        """Get highest priority email for processing"""
        try:
            while self.queue:
                task = heapq.heappop(self.queue)
                
                # Check if task is still valid
                if task.task_id in self.task_registry:
                    task.status = "processing"
                    task.processing_attempts += 1
                    
                    self.logger.info(f"Retrieved task for processing: {task.task_id}")
                    return task
            
            return None
        
        except Exception as e:
            self.logger.error(f"Error getting next email: {e}")
            return None
    
    def complete_task(self, task_id: str, result: Dict = None):
        """Mark task as completed"""
        try:
            if task_id in self.task_registry:
                task = self.task_registry[task_id]
                task.status = "completed"
                
                if result:
                    task.email_data["processing_result"] = result
                
                self.completed_tasks.append(task)
                del self.task_registry[task_id]
                
                self.logger.info(f"Task completed: {task_id}")
                
                if self.persistence_file:
                    self.save_to_file()
        
        except Exception as e:
            self.logger.error(f"Error completing task {task_id}: {e}")
    
    def fail_task(self, task_id: str, error: str = None):
        """Mark task as failed and handle retry logic"""
        try:
            if task_id in self.task_registry:
                task = self.task_registry[task_id]
                
                if task.processing_attempts < task.max_attempts:
                    # Retry: put back in queue with lower priority
                    task.status = "pending"
                    task.priority += 1  # Lower priority for retry
                    heapq.heappush(self.queue, task)
                    
                    self.logger.warning(f"Task failed, retrying: {task_id} (attempt {task.processing_attempts})")
                else:
                    # Max attempts reached
                    task.status = "failed"
                    if error:
                        task.email_data["error"] = error
                    
                    self.failed_tasks.append(task)
                    del self.task_registry[task_id]
                    
                    self.logger.error(f"Task failed permanently: {task_id}")
                
                if self.persistence_file:
                    self.save_to_file()
        
        except Exception as e:
            self.logger.error(f"Error failing task {task_id}: {e}")
    
    def update_priority(self, task_id: str, new_priority: str) -> bool:
        """Update priority of existing task"""
        try:
            if task_id in self.task_registry:
                task = self.task_registry[task_id]
                
                # Remove from current queue
                self.queue = [t for t in self.queue if t.task_id != task_id]
                heapq.heapify(self.queue)
                
                # Update priority and re-add
                task.priority = self.priority_mapping.get(new_priority.lower(), 3)
                heapq.heappush(self.queue, task)
                
                self.logger.info(f"Updated task priority: {task_id} -> {new_priority}")
                return True
            
            return False
        
        except Exception as e:
            self.logger.error(f"Error updating priority for {task_id}: {e}")
            return False
    
    def get_queue_stats(self) -> Dict:
        """Get comprehensive queue statistics"""
        try:
            priority_counts = {"urgent": 0, "high": 0, "normal": 0, "low": 0}
            status_counts = {"pending": 0, "processing": 0, "completed": 0, "failed": 0}
            
            # Count pending tasks
            for task in self.queue:
                if task.priority == 1:
                    priority_counts["urgent"] += 1
                elif task.priority == 2:
                    priority_counts["high"] += 1
                elif task.priority <= 3:
                    priority_counts["normal"] += 1
                else:
                    priority_counts["low"] += 1
                
                status_counts["pending"] += 1
            
            # Count processing tasks
            for task in self.task_registry.values():
                if task.status == "processing":
                    status_counts["processing"] += 1
            
            # Count completed and failed
            status_counts["completed"] = len(self.completed_tasks)
            status_counts["failed"] = len(self.failed_tasks)
            
            # Calculate processing times
            processing_times = []
            for task in self.completed_tasks[-50:]:  # Last 50 completed tasks
                if "processing_result" in task.email_data:
                    processing_time = task.email_data["processing_result"].get("processing_time")
                    if processing_time:
                        processing_times.append(processing_time)
            
            avg_processing_time = sum(processing_times) / len(processing_times) if processing_times else 0
            
            return {
                "total_pending": len(self.queue),
                "total_processing": status_counts["processing"],
                "total_completed": status_counts["completed"],
                "total_failed": status_counts["failed"],
                "priority_breakdown": priority_counts,
                "status_breakdown": status_counts,
                "oldest_pending": min(self.queue, key=lambda x: x.timestamp).timestamp.isoformat() if self.queue else None,
                "avg_processing_time": avg_processing_time,
                "success_rate": status_counts["completed"] / max(1, status_counts["completed"] + status_counts["failed"])
            }
        
        except Exception as e:
            self.logger.error(f"Error getting queue stats: {e}")
            return {}
    
    def get_task_by_id(self, task_id: str) -> Optional[EmailTask]:
        """Get task by ID"""
        return self.task_registry.get(task_id)
    
    def get_tasks_by_status(self, status: str) -> List[EmailTask]:
        """Get all tasks with specific status"""
        if status == "pending":
            return list(self.queue)
        elif status == "processing":
            return [task for task in self.task_registry.values() if task.status == "processing"]
        elif status == "completed":
            return self.completed_tasks
        elif status == "failed":
            return self.failed_tasks
        else:
            return []
    
    def is_duplicate(self, email_id: str) -> bool:
        """Check if email is already in the system"""
        # Check pending tasks
        for task in self.queue:
            if task.email_id == email_id:
                return True
        
        # Check processing tasks
        for task in self.task_registry.values():
            if task.email_id == email_id and task.status == "processing":
                return True
        
        # Check recently completed tasks (last 100)
        for task in self.completed_tasks[-100:]:
            if task.email_id == email_id:
                return True
        
        return False
    
    def cleanup_old_tasks(self, max_completed: int = 1000, max_failed: int = 500):
        """Clean up old completed and failed tasks"""
        try:
            # Keep only the most recent completed tasks
            if len(self.completed_tasks) > max_completed:
                self.completed_tasks = self.completed_tasks[-max_completed:]
            
            # Keep only the most recent failed tasks
            if len(self.failed_tasks) > max_failed:
                self.failed_tasks = self.failed_tasks[-max_failed:]
            
            self.logger.info("Cleaned up old tasks")
            
            if self.persistence_file:
                self.save_to_file()
        
        except Exception as e:
            self.logger.error(f"Error cleaning up tasks: {e}")
    
    def save_to_file(self):
        """Persist queue state to file"""
        try:
            if not self.persistence_file:
                return
            
            data = {
                "queue": [task.to_dict() for task in self.queue],
                "task_registry": {k: v.to_dict() for k, v in self.task_registry.items()},
                "completed_tasks": [task.to_dict() for task in self.completed_tasks[-100:]],  # Keep last 100
                "failed_tasks": [task.to_dict() for task in self.failed_tasks[-50:]]  # Keep last 50
            }
            
            with open(self.persistence_file, 'w') as f:
                json.dump(data, f, indent=2)
        
        except Exception as e:
            self.logger.error(f"Error saving queue to file: {e}")
    
    def load_from_file(self):
        """Load queue state from file"""
        try:
            if not self.persistence_file:
                return
            
            import os
            if not os.path.exists(self.persistence_file):
                return
            
            with open(self.persistence_file, 'r') as f:
                data = json.load(f)
            
            # Restore queue
            self.queue = [EmailTask.from_dict(task_data) for task_data in data.get("queue", [])]
            heapq.heapify(self.queue)
            
            # Restore task registry
            self.task_registry = {
                k: EmailTask.from_dict(v) for k, v in data.get("task_registry", {}).items()
            }
            
            # Restore completed and failed tasks
            self.completed_tasks = [EmailTask.from_dict(task_data) for task_data in data.get("completed_tasks", [])]
            self.failed_tasks = [EmailTask.from_dict(task_data) for task_data in data.get("failed_tasks", [])]
            
            self.logger.info(f"Loaded queue state from {self.persistence_file}")
        
        except Exception as e:
            self.logger.error(f"Error loading queue from file: {e}")