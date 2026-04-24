# Frontend

React 19 single-page application served via Nginx in production.

## Prerequisites

- Node.js 20+

## Setup

```bash
npm install
```

## Development

```bash
npm start
```

Runs the app on http://localhost:3000. Requires the backend to be running on port 5000 (see root README).

By default the app points to `http://localhost:5000` as the API. To override this, set `REACT_APP_API_URL` in a `.env.local` file:

```env
REACT_APP_API_URL=http://your-backend-address:5000
```

## Testing

```bash
npm test -- --watchAll=false
```

## Linting

```bash
npm run lint
```

## Production build

```bash
npm run build
```

Output is written to `build/`. In deployment this is handled automatically by Docker — see the root README.
