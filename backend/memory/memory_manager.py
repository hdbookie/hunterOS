"""
Memory Manager V2
Advanced memory system with compression, pruning, and semantic search
"""

import os
import json
import hashlib
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, timedelta
import numpy as np
from collections import defaultdict
import asyncio
import pickle
import lz4.frame
from enum import Enum

class MemoryType(Enum):
    """Types of memories"""
    EPISODIC = "episodic"  # Specific events
    SEMANTIC = "semantic"   # Facts and knowledge
    PROCEDURAL = "procedural"  # How to do things
    WORKING = "working"     # Current context

class MemoryPriority(Enum):
    """Memory priority levels"""
    CRITICAL = 1.0
    HIGH = 0.8
    MEDIUM = 0.5
    LOW = 0.3
    MINIMAL = 0.1

class MemoryManagerV2:
    """
    Advanced memory management with compression and intelligent retrieval
    """
    
    def __init__(self, database_client=None, cache_client=None):
        self.db = database_client
        self.cache = cache_client
        
        # Memory storage structures
        self.working_memory = {}  # Current context
        self.short_term = defaultdict(list)  # Recent memories by agent
        self.long_term = defaultdict(list)  # Compressed long-term storage
        
        # Memory configuration
        self.working_memory_limit = 10
        self.short_term_limit = 100
        self.compression_threshold = 50
        self.prune_threshold = 0.3
        
        # Memory statistics
        self.access_counts = defaultdict(int)
        self.last_accessed = {}
        self.memory_scores = {}
        
    async def add_memory(
        self, 
        agent: str, 
        content: str, 
        importance: float = 0.5,
        memory_type: MemoryType = MemoryType.EPISODIC,
        metadata: Dict = None
    ) -> str:
        """Add a new memory with automatic management"""
        
        # Generate memory ID
        memory_id = self._generate_memory_id(agent, content)
        
        # Create memory object
        memory = {
            "id": memory_id,
            "agent": agent,
            "content": content,
            "importance": importance,
            "type": memory_type.value,
            "metadata": metadata or {},
            "created_at": datetime.now().isoformat(),
            "access_count": 0,
            "last_accessed": None,
            "compressed": False
        }
        
        # Add to working memory if high importance
        if importance >= MemoryPriority.HIGH.value:
            await self._update_working_memory(memory)
        
        # Add to short-term memory
        self.short_term[agent].append(memory)
        
        # Check if compression needed
        if len(self.short_term[agent]) > self.compression_threshold:
            await self._compress_memories(agent)
        
        # Store in database if available
        if self.db:
            await self.db.store_memory(agent, content, importance)
        
        # Update cache if available
        if self.cache:
            await self._update_cache(memory_id, memory)
        
        return memory_id
    
    async def recall(
        self, 
        query: str, 
        agent: str = None,
        limit: int = 5,
        memory_types: List[MemoryType] = None
    ) -> List[Dict]:
        """Recall relevant memories using semantic search"""
        
        relevant_memories = []
        
        # Search working memory first
        working_matches = await self._search_working_memory(query)
        relevant_memories.extend(working_matches[:2])  # Take top 2
        
        # Search short-term memory
        if agent:
            short_term_matches = await self._search_agent_memories(
                query, agent, self.short_term[agent]
            )
            relevant_memories.extend(short_term_matches[:3])
        
        # Search long-term memory if needed
        if len(relevant_memories) < limit:
            long_term_matches = await self._search_long_term(query, agent)
            relevant_memories.extend(long_term_matches)
        
        # Filter by memory type if specified
        if memory_types:
            type_values = [t.value for t in memory_types]
            relevant_memories = [
                m for m in relevant_memories 
                if m.get("type") in type_values
            ]
        
        # Update access statistics
        for memory in relevant_memories:
            await self._update_access_stats(memory["id"])
        
        # Sort by relevance and importance
        relevant_memories.sort(
            key=lambda m: m.get("relevance", 0) * m.get("importance", 0.5),
            reverse=True
        )
        
        return relevant_memories[:limit]
    
    async def semantic_search(self, query: str, limit: int = 5) -> List[Dict]:
        """Perform semantic search across all memories"""
        
        if self.db:
            # Use pgvector for semantic search
            results = await self.db.semantic_search(
                query=query,
                table="agent_memories",
                limit=limit
            )
            return results
        
        # Fallback to local search
        all_memories = []
        for agent_memories in self.short_term.values():
            all_memories.extend(agent_memories)
        
        # Simple text matching (in production, use embeddings)
        scored_memories = []
        query_lower = query.lower()
        
        for memory in all_memories:
            content_lower = memory["content"].lower()
            score = self._calculate_similarity(query_lower, content_lower)
            memory["relevance"] = score
            scored_memories.append(memory)
        
        scored_memories.sort(key=lambda m: m["relevance"], reverse=True)
        return scored_memories[:limit]
    
    async def _compress_memories(self, agent: str):
        """Compress and consolidate memories for an agent"""
        
        memories = self.short_term[agent]
        
        if len(memories) < self.compression_threshold:
            return
        
        # Group memories by type and topic
        grouped = defaultdict(list)
        for memory in memories:
            key = (memory["type"], self._extract_topic(memory["content"]))
            grouped[key].append(memory)
        
        compressed_memories = []
        
        for (mem_type, topic), group in grouped.items():
            if len(group) > 3:
                # Compress similar memories
                compressed = await self._create_compressed_memory(group)
                compressed_memories.append(compressed)
                
                # Mark original memories as compressed
                for mem in group:
                    mem["compressed"] = True
            else:
                # Keep individual memories
                compressed_memories.extend(group)
        
        # Move compressed memories to long-term storage
        old_memories = [m for m in memories if m["compressed"]]
        self.long_term[agent].extend(old_memories)
        
        # Keep only uncompressed recent memories in short-term
        self.short_term[agent] = [
            m for m in compressed_memories 
            if not m["compressed"]
        ]
        
        # Prune low-importance memories
        await self._prune_memories(agent)
    
    async def _create_compressed_memory(self, memories: List[Dict]) -> Dict:
        """Create a compressed representation of multiple memories"""
        
        # Extract key information
        contents = [m["content"] for m in memories]
        importance = max(m["importance"] for m in memories)
        
        # Create summary (in production, use LLM for summarization)
        summary = f"Consolidated memory from {len(memories)} related events: "
        summary += " | ".join(contents[:3])
        if len(contents) > 3:
            summary += f" ... and {len(contents) - 3} more"
        
        # Compress data
        compressed_data = lz4.frame.compress(
            pickle.dumps(memories),
            compression_level=lz4.frame.COMPRESSIONLEVEL_HIGH
        )
        
        return {
            "id": self._generate_memory_id("compressed", summary),
            "agent": memories[0]["agent"],
            "content": summary,
            "importance": importance,
            "type": memories[0]["type"],
            "metadata": {
                "original_count": len(memories),
                "compressed_data": compressed_data.hex(),
                "date_range": (
                    memories[0]["created_at"],
                    memories[-1]["created_at"]
                )
            },
            "created_at": datetime.now().isoformat(),
            "compressed": True
        }
    
    async def _prune_memories(self, agent: str):
        """Remove low-importance, rarely accessed memories"""
        
        memories = self.short_term[agent] + self.long_term[agent]
        
        for memory in memories:
            # Calculate memory score
            score = self._calculate_memory_score(memory)
            
            if score < self.prune_threshold:
                # Remove from short-term
                if memory in self.short_term[agent]:
                    self.short_term[agent].remove(memory)
                
                # Remove from long-term
                if memory in self.long_term[agent]:
                    self.long_term[agent].remove(memory)
                
                # Archive to database before removal
                if self.db:
                    await self.db.execute(
                        """
                        INSERT INTO archived_memories 
                        (id, agent, content, importance, metadata, archived_at)
                        VALUES ($1, $2, $3, $4, $5, $6)
                        """,
                        memory["id"],
                        memory["agent"],
                        memory["content"],
                        memory["importance"],
                        json.dumps(memory.get("metadata", {})),
                        datetime.now()
                    )
    
    def _calculate_memory_score(self, memory: Dict) -> float:
        """Calculate memory score for pruning decisions"""
        
        # Factors: importance, recency, access frequency
        importance = memory["importance"]
        
        # Recency score (decay over time)
        created_at = datetime.fromisoformat(memory["created_at"])
        age_days = (datetime.now() - created_at).days
        recency = max(0, 1 - (age_days / 30))  # Decay over 30 days
        
        # Access frequency score
        access_count = memory.get("access_count", 0)
        frequency = min(1, access_count / 10)  # Cap at 10 accesses
        
        # Weighted score
        score = (
            importance * 0.4 +
            recency * 0.3 +
            frequency * 0.3
        )
        
        return score
    
    async def _update_working_memory(self, memory: Dict):
        """Update working memory with high-priority information"""
        
        # Add to working memory
        self.working_memory[memory["id"]] = memory
        
        # Maintain size limit
        if len(self.working_memory) > self.working_memory_limit:
            # Remove least important
            sorted_memories = sorted(
                self.working_memory.items(),
                key=lambda x: x[1]["importance"]
            )
            
            # Remove bottom 20%
            to_remove = sorted_memories[:len(sorted_memories) // 5]
            for memory_id, _ in to_remove:
                del self.working_memory[memory_id]
    
    async def _search_working_memory(self, query: str) -> List[Dict]:
        """Search working memory for relevant information"""
        
        results = []
        query_lower = query.lower()
        
        for memory in self.working_memory.values():
            content_lower = memory["content"].lower()
            relevance = self._calculate_similarity(query_lower, content_lower)
            
            if relevance > 0.3:
                memory_copy = memory.copy()
                memory_copy["relevance"] = relevance
                results.append(memory_copy)
        
        return sorted(results, key=lambda x: x["relevance"], reverse=True)
    
    async def _search_agent_memories(
        self, 
        query: str, 
        agent: str, 
        memories: List[Dict]
    ) -> List[Dict]:
        """Search specific agent's memories"""
        
        results = []
        query_lower = query.lower()
        
        for memory in memories:
            content_lower = memory["content"].lower()
            relevance = self._calculate_similarity(query_lower, content_lower)
            
            if relevance > 0.2:
                memory_copy = memory.copy()
                memory_copy["relevance"] = relevance
                results.append(memory_copy)
        
        return sorted(results, key=lambda x: x["relevance"], reverse=True)
    
    async def _search_long_term(self, query: str, agent: str = None) -> List[Dict]:
        """Search long-term compressed memories"""
        
        results = []
        
        if self.db:
            # Search database
            db_results = await self.db.fetch(
                """
                SELECT * FROM agent_memories
                WHERE ($1::text IS NULL OR agent = $1)
                AND to_tsvector('english', content) @@ plainto_tsquery('english', $2)
                LIMIT 10
                """,
                agent,
                query
            )
            
            for row in db_results:
                results.append(dict(row))
        
        # Search local long-term storage
        search_memories = []
        if agent:
            search_memories = self.long_term[agent]
        else:
            for agent_memories in self.long_term.values():
                search_memories.extend(agent_memories)
        
        query_lower = query.lower()
        for memory in search_memories:
            content_lower = memory["content"].lower()
            relevance = self._calculate_similarity(query_lower, content_lower)
            
            if relevance > 0.25:
                memory_copy = memory.copy()
                memory_copy["relevance"] = relevance
                results.append(memory_copy)
        
        return sorted(results, key=lambda x: x.get("relevance", 0), reverse=True)
    
    def _calculate_similarity(self, query: str, content: str) -> float:
        """Calculate simple text similarity (placeholder for embedding similarity)"""
        
        # Simple word overlap similarity
        query_words = set(query.split())
        content_words = set(content.split())
        
        if not query_words or not content_words:
            return 0.0
        
        intersection = query_words & content_words
        union = query_words | content_words
        
        return len(intersection) / len(union)
    
    def _generate_memory_id(self, agent: str, content: str) -> str:
        """Generate unique memory ID"""
        
        import uuid
        # Generate a proper UUID
        return str(uuid.uuid4())
    
    def _extract_topic(self, content: str) -> str:
        """Extract topic from content (placeholder for NLP topic extraction)"""
        
        # Simple keyword extraction
        keywords = ["workout", "meeting", "task", "goal", "meal", "sleep"]
        content_lower = content.lower()
        
        for keyword in keywords:
            if keyword in content_lower:
                return keyword
        
        return "general"
    
    async def _update_access_stats(self, memory_id: str):
        """Update memory access statistics"""
        
        self.access_counts[memory_id] += 1
        self.last_accessed[memory_id] = datetime.now()
        
        # Update in database if available
        if self.db:
            await self.db.execute(
                """
                UPDATE agent_memories
                SET access_count = access_count + 1,
                    last_accessed = NOW()
                WHERE id = $1
                """,
                memory_id
            )
    
    async def _update_cache(self, memory_id: str, memory: Dict):
        """Update cache with memory"""
        
        if self.cache:
            # Store in Redis with expiration
            await self.cache.setex(
                f"memory:{memory_id}",
                3600,  # 1 hour TTL
                json.dumps(memory)
            )
    
    async def get_context_summary(self, agent: str = None) -> Dict:
        """Get summary of current memory context"""
        
        summary = {
            "working_memory_count": len(self.working_memory),
            "total_memories": 0,
            "memory_distribution": {},
            "recent_topics": [],
            "high_importance_items": []
        }
        
        # Count memories by agent
        for ag, memories in self.short_term.items():
            if agent is None or ag == agent:
                summary["total_memories"] += len(memories)
                summary["memory_distribution"][ag] = len(memories)
        
        # Extract recent topics
        recent_memories = []
        for memories in self.short_term.values():
            recent_memories.extend(memories[-10:])
        
        topics = [self._extract_topic(m["content"]) for m in recent_memories]
        summary["recent_topics"] = list(set(topics))
        
        # Get high importance items
        for memory in self.working_memory.values():
            if memory["importance"] >= MemoryPriority.HIGH.value:
                summary["high_importance_items"].append({
                    "agent": memory["agent"],
                    "content": memory["content"][:100],
                    "importance": memory["importance"]
                })
        
        return summary