# ClearCare Platform Frontend

Next.js 14 (App Router) frontend with Auth0 authentication and responsive UI.

## Local Development

```bash
# Install dependencies
npm install

# Set up environment
cp .env.local.example .env.local
# Edit .env.local with your Auth0 credentials

# Start dev server
npm run dev
```

Visit http://localhost:3000

## Build

```bash
# Production build
npm run build

# Start production server
npm start
```

## Project Structure

```
app/
├── layout.tsx           # Root layout with Auth0
├── page.tsx             # Dashboard
├── upload/
│   └── page.tsx         # Upload page
├── runs/
│   ├── page.tsx         # Runs listing
│   └── [id]/page.tsx    # Run detail
├── (components)/        # Reusable components
│   ├── Navigation.tsx
│   ├── Charts.tsx
│   ├── UploadForm.tsx
│   └── RunsTable.tsx
└── api/auth/            # Auth0 routes
    ├── [auth0]/route.ts
    └── token/route.ts

lib/
└── api.ts               # API client with auth

middleware.ts            # Tenant resolution
```

## Features

- Auth0 authentication
- Tenant-aware routing
- File upload with drag-and-drop
- Real-time validation status
- Analytics dashboard with charts
- Responsive design (Tailwind CSS)

