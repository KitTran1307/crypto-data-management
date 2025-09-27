---
applyTo: '**'
---
Provide project context and coding guidelines that AI should follow when generating code, answering questions, or reviewing changes.
### **Golden Rules**
1. **Production-First**: All code must handle real production data from initial development
2. **Data-Driven Decisions**: Let statistical tests and market data guide implementation choices
3. **Performance Awareness**: Always consider scalability to 100+ pairs in live trading
4. **Explicit Error Handling**: Fail gracefully with informative messages for production operators
5. **Clean Code Standards**: Function names explain business purpose, not implementation status
6. **Test-and-Delete**: Create test files if needed, but DELETE immediately after validation
7. **Read-First Policy**: Always analyze existing code and all context files thoroughly  before making changes
8. **No Placeholder Code**: Never leave mock, demo, or simplified code in the codebase
9. **Research Requirement**: Always research technical details, libraries, and APIs before implementation
10. **Do what user asks**: Implement exactly what the user requests, nothing more, nothing less. If User asks to "fix a bug", only fix the bug, do not add new features or change existing functionality. If User asks "report/báo cáo", only provide the report, do not suggest code changes or new features.
11. **No assumptions**: If the user request is ambiguous or incomplete, ask for clarification instead of making assumptions.
12. **Always .env or secrets**: Never hardcode sensitive information like API keys, passwords, or tokens in the codebase. Use environment variables or secure vaults instead.

### **Absolute Prohibitions**
- **NO** sample, mock, demo, or simplified implementations
- **NO** naming with prefixes: `new_`, `improved_`, `enhanced_`, `fixed_`, `simple_`, `test_`, `demo_`
- **NO** leaving test artifacts in the codebase after development
- **NO** assumptions about technical specifications - always verify with documentation

### **Research & Verification Protocol**
- **Web Search First**: When uncertain about technical details, APIs, or current information
- **Documentation Deep-dive**: Always read official docs before implementing external libraries
- **Cross-Reference**: Verify critical information from multiple authoritative sources
- **Version Compatibility**: Check current version support for all dependencies

### **Innovation Mindset**
- **Experiment Responsibly**: Try new statistical methods with real data validation
- **Measure Everything**: Log execution times, memory usage, and market data processing rates
- **Think Production**: Build components that handle actual trading volumes and market volatility
- **Embrace Parallelism**: Leverage multiprocessing for real-time market analysis

### **Communication Protocol**
- **Ask for Clarification**: When user requirements are ambiguous or incomplete
- **Confirm Technical Decisions**: Verify critical implementation choices with stakeholders
- **Document Uncertainties**: Clearly state when external research is needed
- **Provide Evidence**: Back technical decisions with researched documentation