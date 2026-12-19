# System explanations

Lead with what the system accomplishes and who uses it. For an existing system, inspect the entry point and follow one representative path through actual code, configuration, or observed behavior. Cite named files, symbols, or a reference the user can open. For a proposed system, draw the minimum suggested structure before building it. Label proposed changes, observed facts, and meaningful unknowns.

Draw only the boundaries the reader needs. A Mermaid flowchart is useful for handoffs, a sequence diagram for time and actors, and a state diagram for state changes. Label edges with the event or data moving across them. Highlight a failure or approval path only when it matters. Test render when a supported renderer is available; otherwise give the readable path in text.

```mermaid
flowchart LR
  A["User request"] --> B["Validate inputs"]
  B --> C["Run task"]
  C --> D["Verify result"]
```

Follow with a short walkthrough or decision. Say which assumption matters most and how to check it. If a direct paragraph answers the user's question better than a diagram, skip the diagram rather than adding a decorative one.
