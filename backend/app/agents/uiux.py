"""
UI/UX Agent - Frontend design and user experience optimization.

Responsible for:
- UI component design
- Responsive layout implementation
- Accessibility (WCAG) compliance
- User flow optimization
- Design system implementation
"""

import asyncio
from typing import Any, Dict, List

from app.agents.base import (
    AgentCapability,
    AgentContext,
    AgentResult,
    AgentType,
    BaseAgent,
)
from app.llm.base import TaskComplexity


class UIUXAgent(BaseAgent):
    """
    Agent specialized in UI/UX design and user experience.
    """

    def __init__(self):
        super().__init__(
            agent_type=AgentType.UIUX,
            capabilities=[
                AgentCapability.UI_DESIGN,
                AgentCapability.UX_ANALYSIS,
                AgentCapability.CODE_GENERATION,
                AgentCapability.REVIEW,
            ],
            default_complexity=TaskComplexity.MEDIUM,
        )

    async def execute(self, context: AgentContext) -> AgentResult:
        """
        Execute UI/UX design task.

        Args:
            context: Task execution context

        Returns:
            AgentResult with UI/UX design and implementation
        """
        task = context.task

        try:
            # Route to appropriate method based on task
            if "component" in task.name.lower():
                result = await self._design_component(context)
            elif "layout" in task.name.lower() or "responsive" in task.name.lower():
                result = await self._design_layout(context)
            elif "accessibility" in task.name.lower() or "a11y" in task.name.lower():
                result = await self._implement_accessibility(context)
            elif "user flow" in task.name.lower() or "ux" in task.name.lower():
                result = await self._optimize_user_flow(context)
            elif "design system" in task.name.lower():
                result = await self._create_design_system(context)
            elif "review" in task.name.lower():
                result = await self._review_ui_ux(context)
            else:
                result = await self._design_component(context)

            return result

        except Exception as e:
            return AgentResult(
                success=False,
                output="",
                error_message=f"UI/UX design failed: {str(e)}",
            )

    async def _design_component(self, context: AgentContext) -> AgentResult:
        """
        Design and implement a UI component.

        Args:
            context: Task execution context

        Returns:
            AgentResult with component implementation
        """
        prompt = f"""
You are an expert UI/UX designer and frontend developer. Design and implement the following UI component:

Requirements: {context.task.description}

Project Context:
- Framework: {context.task_data.get('framework', 'React')}
- Styling: {context.task_data.get('styling', 'CSS/Tailwind')}
- Design System: {context.task_data.get('design_system', 'Custom')}

Provide a complete implementation including:

1. **Component Design**
   - Visual design description
   - Layout structure
   - Color scheme and typography
   - Interactive states (hover, active, disabled, etc.)

2. **Implementation**
   - Complete component code
   - Props/API interface
   - State management
   - Event handlers

3. **Styling**
   - CSS/SCSS or styled-components
   - Responsive breakpoints
   - Animations and transitions

4. **Accessibility**
   - ARIA labels and roles
   - Keyboard navigation
   - Screen reader support
   - Focus management

5. **Usage Example**
   - Example implementation
   - Common use cases
   - Prop variations

6. **Best Practices**
   - Performance considerations
   - Browser compatibility
   - Mobile-first approach

Format the code with proper syntax highlighting and documentation.
        """

        llm_response = await self.generate_with_llm(
            prompt=prompt,
            complexity=TaskComplexity.MEDIUM,
            task_type="ui_component_design",
        )

        component_code = llm_response.content

        # Determine file path based on framework
        framework = context.task_data.get('framework', 'React').lower()
        if 'react' in framework:
            file_path = f"{context.workspace_path}/src/components/{context.task.name}.tsx"
        elif 'vue' in framework:
            file_path = f"{context.workspace_path}/src/components/{context.task.name}.vue"
        else:
            file_path = f"{context.workspace_path}/src/components/{context.task.name}.js"

        return AgentResult(
            success=True,
            output=component_code,
            files_created=[file_path],
            metadata={
                "component_name": context.task.name,
                "framework": framework,
                "design_type": "ui_component",
            },
            llm_response=llm_response,
        )

    async def _design_layout(self, context: AgentContext) -> AgentResult:
        """
        Design responsive layout.

        Args:
            context: Task execution context

        Returns:
            AgentResult with layout implementation
        """
        prompt = f"""
You are an expert in responsive web design. Create a responsive layout for:

Requirements: {context.task.description}

Provide a complete responsive layout including:

1. **Layout Structure**
   - Grid/flexbox system
   - Container structure
   - Spacing system
   - Breakpoint strategy

2. **Responsive Behavior**
   - Mobile (< 640px)
   - Tablet (640px - 1024px)
   - Desktop (> 1024px)
   - Large screens (> 1920px)

3. **CSS Implementation**
   - Base styles
   - Media queries
   - Utility classes (if applicable)
   - CSS Grid/Flexbox patterns

4. **Performance**
   - Critical CSS
   - Lazy loading considerations
   - Image optimization strategy

5. **Accessibility**
   - Semantic HTML structure
   - ARIA landmarks
   - Skip navigation
   - Focus indicators

6. **Browser Support**
   - Fallbacks for older browsers
   - Progressive enhancement
   - Feature detection

Provide clean, production-ready code with detailed comments.
        """

        llm_response = await self.generate_with_llm(
            prompt=prompt,
            complexity=TaskComplexity.MEDIUM,
            task_type="responsive_layout",
        )

        layout_code = llm_response.content

        return AgentResult(
            success=True,
            output=layout_code,
            files_created=[
                f"{context.workspace_path}/src/layouts/{context.task.name}.css",
                f"{context.workspace_path}/src/layouts/{context.task.name}.html",
            ],
            metadata={
                "layout_type": "responsive",
                "design_type": "layout",
            },
            llm_response=llm_response,
        )

    async def _implement_accessibility(self, context: AgentContext) -> AgentResult:
        """
        Implement accessibility features.

        Args:
            context: Task execution context

        Returns:
            AgentResult with accessibility improvements
        """
        prompt = f"""
You are a WCAG accessibility expert. Improve accessibility for:

Component/Page: {context.task.description}

Current Code: {context.task_data.get('current_code', 'Not provided')}

Provide comprehensive accessibility improvements including:

1. **WCAG 2.1 Level AA Compliance**
   - Perceivable (alt text, captions, color contrast)
   - Operable (keyboard navigation, time limits, seizures)
   - Understandable (readable, predictable, input assistance)
   - Robust (compatible, parseable)

2. **ARIA Implementation**
   - Proper roles (button, navigation, main, etc.)
   - States (aria-expanded, aria-selected, etc.)
   - Properties (aria-label, aria-describedby, etc.)
   - Live regions (aria-live, aria-atomic)

3. **Keyboard Navigation**
   - Tab order
   - Focus management
   - Keyboard shortcuts
   - Escape key handling

4. **Screen Reader Support**
   - Semantic HTML
   - Descriptive labels
   - Status announcements
   - Context information

5. **Visual Accessibility**
   - Color contrast ratios (4.5:1 minimum)
   - Focus indicators (3:1 contrast)
   - Text sizing and scaling
   - Motion and animation controls

6. **Testing Checklist**
   - Keyboard-only navigation test
   - Screen reader test
   - Color contrast check
   - Automated testing recommendations

Provide the improved code with detailed comments explaining each accessibility feature.
        """

        llm_response = await self.generate_with_llm(
            prompt=prompt,
            complexity=TaskComplexity.MEDIUM,
            task_type="accessibility",
        )

        accessibility_improvements = llm_response.content

        return AgentResult(
            success=True,
            output=accessibility_improvements,
            metadata={
                "wcag_level": "AA",
                "design_type": "accessibility",
            },
            llm_response=llm_response,
        )

    async def _optimize_user_flow(self, context: AgentContext) -> AgentResult:
        """
        Optimize user experience and flow.

        Args:
            context: Task execution context

        Returns:
            AgentResult with UX optimizations
        """
        prompt = f"""
You are a UX optimization expert. Analyze and improve the user experience for:

User Flow: {context.task.description}

Current Implementation: {context.task_data.get('current_implementation', 'Not provided')}

Provide comprehensive UX analysis and improvements including:

1. **User Flow Analysis**
   - Current flow diagram (Mermaid)
   - Pain points and friction
   - Drop-off points
   - Cognitive load assessment

2. **Improvements**
   - Simplified flow diagram
   - Reduced steps
   - Better information hierarchy
   - Clear call-to-actions

3. **Micro-interactions**
   - Loading states
   - Success/error feedback
   - Progress indicators
   - Transitions and animations

4. **Form UX** (if applicable)
   - Input validation feedback
   - Error messages
   - Autofill support
   - Smart defaults

5. **Performance UX**
   - Perceived performance improvements
   - Skeleton screens
   - Optimistic UI updates
   - Progressive disclosure

6. **Mobile UX**
   - Touch targets (44x44px minimum)
   - Thumb-friendly zones
   - Swipe gestures
   - Native-feeling interactions

7. **Metrics to Track**
   - Task completion rate
   - Time on task
   - Error rate
   - User satisfaction

Provide actionable recommendations with implementation examples.
        """

        llm_response = await self.generate_with_llm(
            prompt=prompt,
            complexity=TaskComplexity.HIGH,
            task_type="ux_optimization",
        )

        ux_analysis = llm_response.content

        return AgentResult(
            success=True,
            output=ux_analysis,
            metadata={
                "analysis_type": "user_flow",
                "design_type": "ux_optimization",
            },
            llm_response=llm_response,
        )

    async def _create_design_system(self, context: AgentContext) -> AgentResult:
        """
        Create a design system.

        Args:
            context: Task execution context

        Returns:
            AgentResult with design system
        """
        prompt = f"""
You are a design system architect. Create a comprehensive design system for:

Project: {context.task.description}

Brand Requirements: {context.task_data.get('brand_requirements', 'Modern, clean, professional')}

Create a complete design system including:

1. **Design Tokens**
   - Colors (primary, secondary, semantic)
   - Typography scale
   - Spacing scale
   - Border radius
   - Shadows
   - Z-index scale

2. **Component Library**
   - Buttons (variants: primary, secondary, ghost, danger)
   - Inputs (text, select, checkbox, radio)
   - Cards
   - Modals
   - Navigation
   - Tables
   - Forms

3. **Layout System**
   - Grid system
   - Container widths
   - Breakpoints
   - Spacing utilities

4. **Typography**
   - Font families
   - Font sizes
   - Line heights
   - Font weights
   - Letter spacing

5. **Color System**
   - Primary palette
   - Secondary palette
   - Semantic colors (success, warning, error, info)
   - Neutral grays
   - Color usage guidelines

6. **Iconography**
   - Icon library recommendation
   - Icon sizes
   - Icon usage guidelines

7. **Documentation**
   - Usage examples
   - Do's and don'ts
   - Accessibility notes
   - Code snippets

Provide the design system as CSS variables, tokens file (JSON), and documentation.
        """

        llm_response = await self.generate_with_llm(
            prompt=prompt,
            complexity=TaskComplexity.HIGH,
            task_type="design_system",
        )

        design_system = llm_response.content

        return AgentResult(
            success=True,
            output=design_system,
            files_created=[
                f"{context.workspace_path}/src/design-system/tokens.json",
                f"{context.workspace_path}/src/design-system/styles.css",
                f"{context.workspace_path}/docs/design-system.md",
            ],
            metadata={
                "design_type": "design_system",
            },
            llm_response=llm_response,
        )

    async def _review_ui_ux(self, context: AgentContext) -> AgentResult:
        """
        Review UI/UX implementation.

        Args:
            context: Task execution context

        Returns:
            AgentResult with review feedback
        """
        prompt = f"""
You are a senior UI/UX reviewer. Review the following implementation:

Component/Page: {context.task.description}

Code: {context.task_data.get('code_to_review', 'Not provided')}

Provide a comprehensive UI/UX review including:

1. **Visual Design**
   - Consistency with design system
   - Visual hierarchy
   - Whitespace usage
   - Color and contrast

2. **User Experience**
   - User flow effectiveness
   - Clarity of actions
   - Feedback mechanisms
   - Error handling

3. **Accessibility**
   - WCAG compliance issues
   - Keyboard navigation
   - Screen reader support
   - Color contrast

4. **Responsive Design**
   - Mobile experience
   - Breakpoint behavior
   - Touch target sizes
   - Content reflow

5. **Performance**
   - Render-blocking resources
   - Layout shifts
   - Animation performance
   - Image optimization

6. **Best Practices**
   - Code organization
   - Reusability
   - Maintainability
   - Documentation

7. **Recommendations**
   - High priority fixes
   - Medium priority improvements
   - Nice-to-have enhancements
   - Implementation guidance

Rate each category (1-5) and provide specific, actionable feedback.
        """

        llm_response = await self.generate_with_llm(
            prompt=prompt,
            complexity=TaskComplexity.MEDIUM,
            task_type="ui_ux_review",
        )

        review = llm_response.content

        return AgentResult(
            success=True,
            output=review,
            metadata={
                "review_type": "ui_ux",
            },
            llm_response=llm_response,
        )


# Create singleton instance
uiux_agent = UIUXAgent()
