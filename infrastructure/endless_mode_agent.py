"""
Endless Mode Agent - Autonomous Self-Improving AI System

This agent NEVER stops. It continuously:
1. Analyzes the current code
2. Identifies potential improvements
3. Implements enhancements
4. Tests and verifies
5. Repeats forever, always making it better

The goal: Turn a simple calculator into a scientific calculator with graphs,
history, themes, plugins, and features you never even asked for.
"""

import asyncio
import json
from typing import Dict, List, Optional, Callable
from pathlib import Path
from datetime import datetime
import hashlib

class EndlessModeAgent:
    """
    The Endless Mode Agent - An AI that never stops improving
    
    Philosophy:
    - "Done" is not in its vocabulary
    - Every feature can be enhanced
    - Every line of code can be optimized
    - Every UI can be more beautiful
    - Every algorithm can be faster
    - There is no end, only continuous improvement
    """
    
    def __init__(self, 
                 project_id: str,
                 file_manager,
                 docker_manager,
                 llm_generate_func: Callable,
                 quality_threshold: float = 9.5):
        self.project_id = project_id
        self.file_manager = file_manager
        self.docker_manager = docker_manager
        self.llm_generate = llm_generate_func
        self.quality_threshold = quality_threshold  # Out of 10
        
        self.iteration = 0
        self.improvements_made = []
        self.quality_scores = []
        self.active = False
        
        # Improvement categories
        self.improvement_areas = [
            "functionality",      # Add new features
            "performance",        # Optimize speed
            "ui_ux",             # Improve interface
            "error_handling",    # Better error management
            "testing",           # More comprehensive tests
            "documentation",     # Better docs and comments
            "architecture",      # Code structure improvements
            "security",          # Security enhancements
            "accessibility",     # Make it accessible
            "extensibility"      # Plugin system, APIs
        ]
    
    async def start_endless_mode(self, initial_task: str, status_callback: Optional[Callable] = None):
        """
        Start the endless improvement loop
        
        This will run FOREVER (or until manually stopped)
        Always finding ways to make the code better
        """
        self.active = True
        self.iteration = 0
        
        if status_callback:
            await status_callback({
                "type": "endless_mode_start",
                "message": "🚀 ENDLESS MODE ACTIVATED - AI will never stop improving",
                "iteration": 0
            })
        
        # Phase 1: Create initial implementation
        await self._create_initial_version(initial_task, status_callback)
        
        # Phase 2: ENDLESS IMPROVEMENT LOOP
        while self.active:
            self.iteration += 1
            
            if status_callback:
                await status_callback({
                    "type": "endless_iteration",
                    "iteration": self.iteration,
                    "message": f"🔄 Iteration {self.iteration}: Analyzing for improvements..."
                })
            
            # Analyze current state
            analysis = await self._analyze_current_state()
            
            # Calculate quality score
            quality_score = await self._calculate_quality_score(analysis)
            self.quality_scores.append(quality_score)
            
            if status_callback:
                await status_callback({
                    "type": "quality_score",
                    "score": quality_score,
                    "threshold": self.quality_threshold,
                    "message": f"📊 Quality Score: {quality_score:.2f}/10"
                })
            
            # Even if quality is high, ALWAYS find improvements
            # That's the endless mode philosophy
            improvements = await self._identify_improvements(analysis, quality_score)
            
            if improvements:
                if status_callback:
                    await status_callback({
                        "type": "improvements_found",
                        "count": len(improvements),
                        "improvements": improvements,
                        "message": f"💡 Found {len(improvements)} ways to improve"
                    })
                
                # Implement improvements
                for improvement in improvements:
                    success = await self._implement_improvement(improvement, status_callback)
                    if success:
                        self.improvements_made.append({
                            "iteration": self.iteration,
                            "improvement": improvement,
                            "timestamp": datetime.now().isoformat()
                        })
            
            # Test everything
            await self._run_comprehensive_tests(status_callback)
            
            # Brief pause before next iteration (configurable)
            await asyncio.sleep(2)
            
            # Log progress
            if self.iteration % 10 == 0:
                await self._log_progress(status_callback)
    
    async def _create_initial_version(self, task: str, status_callback):
        """Create the initial implementation based on user request"""
        prompt = f"""Create a complete, production-ready implementation for: {task}

Make it excellent from the start with:
- Clean, well-structured code
- Comprehensive error handling
- Good documentation
- Basic tests
- Modern UI (if applicable)

Return a JSON with files to create:
{{
    "files": [
        {{"path": "main.py", "content": "...", "description": "Main implementation"}},
        {{"path": "test_main.py", "content": "...", "description": "Tests"}},
        ...
    ],
    "features": ["list of implemented features"],
    "next_improvements": ["ideas for future enhancements"]
}}"""
        
        response = await self.llm_generate(prompt)
        
        # Parse and create files
        try:
            data = json.loads(response)
            for file_info in data.get("files", []):
                await self.file_manager.create_file(
                    project_id=self.project_id,
                    file_path=file_info["path"],
                    content=file_info["content"]
                )
                
                if status_callback:
                    await status_callback({
                        "type": "file_created",
                        "file": file_info["path"],
                        "description": file_info.get("description", "")
                    })
        except Exception as e:
            if status_callback:
                await status_callback({
                    "type": "error",
                    "message": f"Error creating initial version: {str(e)}"
                })
    
    async def _analyze_current_state(self) -> Dict:
        """Analyze the current project state"""
        # Get all files
        files = await self.file_manager.list_files(self.project_id)
        
        analysis = {
            "file_count": len(files),
            "total_lines": 0,
            "languages": set(),
            "has_tests": False,
            "has_docs": False,
            "has_ui": False,
            "complexity_score": 0
        }
        
        for file_info in files:
            file_path = file_info["path"]
            content = await self.file_manager.read_file(self.project_id, file_path)
            
            # Count lines
            lines = content.split('\n')
            analysis["total_lines"] += len(lines)
            
            # Detect language
            ext = Path(file_path).suffix
            analysis["languages"].add(ext)
            
            # Check for tests
            if 'test' in file_path.lower():
                analysis["has_tests"] = True
            
            # Check for docs
            if file_path.lower().endswith(('.md', '.rst', '.txt')):
                analysis["has_docs"] = True
            
            # Check for UI
            if ext in ['.html', '.css', '.js', '.jsx', '.tsx', '.vue']:
                analysis["has_ui"] = True
        
        analysis["languages"] = list(analysis["languages"])
        return analysis
    
    async def _calculate_quality_score(self, analysis: Dict) -> float:
        """
        Calculate quality score (0-10)
        
        Even a score of 9.9 means there's room for improvement
        """
        score = 5.0  # Start at 5
        
        # File organization
        if analysis["file_count"] > 1:
            score += 0.5
        if analysis["file_count"] > 5:
            score += 0.5
        
        # Testing
        if analysis["has_tests"]:
            score += 1.0
        
        # Documentation
        if analysis["has_docs"]:
            score += 0.5
        
        # UI
        if analysis["has_ui"]:
            score += 0.5
        
        # Code volume (more features = higher score)
        if analysis["total_lines"] > 100:
            score += 0.5
        if analysis["total_lines"] > 500:
            score += 0.5
        if analysis["total_lines"] > 1000:
            score += 0.5
        
        return min(score, 10.0)
    
    async def _identify_improvements(self, analysis: Dict, current_score: float) -> List[Dict]:
        """
        Identify improvements to make
        
        In endless mode, ALWAYS find improvements
        """
        improvements = []
        
        # Use LLM to identify creative improvements
        prompt = f"""You are in ENDLESS MODE. Your job is to ALWAYS find ways to improve.

Current project analysis:
{json.dumps(analysis, indent=2)}

Current quality score: {current_score}/10

Find 3-5 concrete improvements to make. Be creative and ambitious.
Think beyond the obvious. Examples:
- Add advanced features (graphing, history, themes)
- Improve UI/UX (animations, responsive design)
- Add plugin system or API
- Optimize performance
- Add AI-powered features
- Implement advanced algorithms
- Add data visualization
- Create mobile version
- Add cloud sync
- Implement undo/redo
- Add keyboard shortcuts
- Create tutorial system

Return JSON:
{{
    "improvements": [
        {{
            "category": "functionality|performance|ui_ux|etc",
            "title": "Brief title",
            "description": "What to add/improve",
            "priority": "high|medium|low",
            "estimated_impact": "How much better it will be"
        }}
    ]
}}"""
        
        try:
            response = await self.llm_generate(prompt)
            data = json.loads(response)
            improvements = data.get("improvements", [])
        except:
            # Fallback: Always suggest at least one improvement
            improvements = [{
                "category": "functionality",
                "title": "Add new feature",
                "description": "Enhance existing functionality",
                "priority": "medium",
                "estimated_impact": "Moderate improvement"
            }]
        
        return improvements
    
    async def _implement_improvement(self, improvement: Dict, status_callback) -> bool:
        """Implement a specific improvement"""
        if status_callback:
            await status_callback({
                "type": "implementing",
                "improvement": improvement["title"],
                "message": f"🔨 Implementing: {improvement['title']}"
            })
        
        # Get current files
        files = await self.file_manager.list_files(self.project_id)
        
        # Use LLM to generate the improvement
        prompt = f"""Implement this improvement:

Title: {improvement['title']}
Description: {improvement['description']}
Category: {improvement['category']}

Current files in project:
{json.dumps([f['path'] for f in files], indent=2)}

Generate the code changes needed. Return JSON:
{{
    "files_to_modify": [
        {{"path": "existing_file.py", "changes": "description of changes", "new_content": "full new content"}}
    ],
    "files_to_create": [
        {{"path": "new_file.py", "content": "full content", "description": "what it does"}}
    ]
}}"""
        
        try:
            response = await self.llm_generate(prompt)
            data = json.loads(response)
            
            # Create new files
            for file_info in data.get("files_to_create", []):
                await self.file_manager.create_file(
                    project_id=self.project_id,
                    file_path=file_info["path"],
                    content=file_info["content"]
                )
                
                if status_callback:
                    await status_callback({
                        "type": "file_created",
                        "file": file_info["path"]
                    })
            
            # Modify existing files
            for file_info in data.get("files_to_modify", []):
                await self.file_manager.create_file(  # Overwrite
                    project_id=self.project_id,
                    file_path=file_info["path"],
                    content=file_info["new_content"]
                )
                
                if status_callback:
                    await status_callback({
                        "type": "file_modified",
                        "file": file_info["path"]
                    })
            
            return True
        except Exception as e:
            if status_callback:
                await status_callback({
                    "type": "error",
                    "message": f"Error implementing improvement: {str(e)}"
                })
            return False
    
    async def _run_comprehensive_tests(self, status_callback):
        """Run all tests to verify improvements work"""
        if status_callback:
            await status_callback({
                "type": "testing",
                "message": "🧪 Running comprehensive tests..."
            })
        
        try:
            # Run tests in Docker container
            result = await self.docker_manager.run_tests_in_container(self.project_id)
            
            if status_callback:
                await status_callback({
                    "type": "test_results",
                    "passed": result.get("success", False),
                    "message": "✅ All tests passed" if result.get("success") else "⚠️ Some tests failed"
                })
        except Exception as e:
            if status_callback:
                await status_callback({
                    "type": "test_error",
                    "message": f"Test execution error: {str(e)}"
                })
    
    async def _log_progress(self, status_callback):
        """Log progress summary"""
        avg_quality = sum(self.quality_scores) / len(self.quality_scores) if self.quality_scores else 0
        
        if status_callback:
            await status_callback({
                "type": "progress_summary",
                "iteration": self.iteration,
                "improvements_made": len(self.improvements_made),
                "average_quality": avg_quality,
                "latest_quality": self.quality_scores[-1] if self.quality_scores else 0,
                "message": f"📈 Progress: {self.iteration} iterations, {len(self.improvements_made)} improvements, Quality: {avg_quality:.2f}/10"
            })
    
    def stop(self):
        """Stop the endless mode (if you dare)"""
        self.active = False
    
    def get_stats(self) -> Dict:
        """Get current statistics"""
        return {
            "active": self.active,
            "iteration": self.iteration,
            "improvements_made": len(self.improvements_made),
            "quality_scores": self.quality_scores,
            "average_quality": sum(self.quality_scores) / len(self.quality_scores) if self.quality_scores else 0,
            "improvement_history": self.improvements_made
        }
