# Conversation visualization

Start with the user's question, not a chart type. Use a labeled comparison for values, a line for ordered change, a diagram for flow, and interaction only when a user-controlled input changes the conclusion. Include units, meaningful ranges, source or provenance, and a compact text or table alternative. Distinguish zero from missing data and actual measurements from forecast or sample data.

When the conversation exposes a visualization surface, follow the interface and delivery contract it exposes and test the rendered result. When it does not, show a readable summary. If a portable interactive artifact serves the same request, adapt [the offline comparison starter](../assets/comparison.html) and deliver it using the real attachment or allowed preview surface. Never paste a client-specific marker unless the host exposes and documents that mechanism. App edits belong in the app, not a stand-in conversation widget.

Use no network calls from a private visual, and never place private source rows in third-party links. Prefer native controls, keyboard operation, text values and visible focus. Check the first rendered state, one input change, a narrow viewport, and the non-interactive fallback. A static file opening is not proof an interaction works.
