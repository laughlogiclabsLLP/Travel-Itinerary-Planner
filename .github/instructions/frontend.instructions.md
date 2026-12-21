---
applyTo: "frontend/src/**/*.{ts,tsx}"
---
Use TypeScript strict mode. Use the shared API client in `src/lib/api.ts`. Components must be keyboard accessible. A control that depends on an integration must read `/config/features` and render disabled with a tooltip instead of hiding.