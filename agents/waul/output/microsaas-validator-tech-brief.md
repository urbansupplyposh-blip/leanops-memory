# MicroSaaS Validator - Technical Architecture Brief
**Prepared by:** Tim (Technical Lead, LeanOps HQ)  
**Project:** MicroSaaS Validator — Landing Page Generator + Waitlist Tool  
**Date:** 2026-02-14  
**Status:** 🟢 Approved for Development  

---

## 1. Tech Stack Recommendation

### Frontend: Next.js 15 (App Router)
| Aspect | Decision | Rationale |
|--------|----------|-----------|
| Framework | Next.js 15 + React 19 | Full-stack React, server components, edge-ready |
| Styling | Tailwind CSS + shadcn/ui | Rapid UI, copy-paste components, consistent design |
| State | Zustand + React Query | Simple global state, robust server caching |
| Forms | React Hook Form + Zod | Type-safe validation, minimal boilerplate |
| Drag/Drop | @dnd-kit/core | Modern, accessible drag-and-drop for landing builder |

### Backend: Next.js API Routes + Server Actions
| Aspect | Decision | Rationale |
|--------|----------|-----------|
| Runtime | Next.js API Routes / Server Actions | One codebase, no context switching |
| Auth | NextAuth.js v5 (Auth.js) | OAuth (Google/GitHub), credentials, session management |
| Validation | Zod | End-to-end type safety |
| Background Jobs | Inngest | Serverless-friendly, idempotent, retry logic built-in |

### Database: PostgreSQL + Prisma
| Aspect | Decision | Rationale |
|--------|----------|-----------|
| Primary DB | PostgreSQL (Supabase or Neon) | Relational data, JSON support for landing page blocks |
| ORM | Prisma | Type-safe queries, migrations, great DX |
| Cache | Upstash Redis | Rate limiting, session cache, waitlist counters |
| File Storage | Cloudflare R2 (S3-compatible) | Cheap image/assets storage, CDN included |

### Hosting: Vercel (Primary) + Supabase (DB)
| Service | Role | Est. Monthly Cost |
|---------|------|-------------------|
| Vercel Pro | Frontend + Edge Functions | $20-40 (scaled) |
| Supabase | PostgreSQL + Auth | $0-25 (start free) |
| Upstash | Redis cache | $0-10 |
| Cloudflare R2 | Asset storage | $0-5 (negligible) |

**Total MVP hosting cost: ~$25-50/month**

---

## 2. MVP Feature Breakdown

### Core Features

| Feature | Complexity | Est. Hours | Description |
|---------|-----------|------------|-------------|
| **Auth System** | Medium | 8h | Sign up/in with Google/GitHub, magic links, session mgmt |
| **Project Dashboard** | Low | 4h | List, create, archive MicroSaaS projects |
| **Landing Page Builder** | High | 20h | Drag-drop editor, 5 base components (hero, features, CTA, pricing, footer) |
| **Theme System** | Medium | 6h | Light/dark + 3 preset color palettes |
| **Live Preview** | Medium | 6h | Real-time preview, mobile/desktop toggle |
| **Custom Domain** | High | 12h | DNS setup, SSL, subdomain routing, validation |
| **Waitlist Form** | Low | 4h | Embed form, validation, duplicate prevention |
| **Waitlist Dashboard** | Medium | 8h | List view, export CSV, basic analytics (signup count, referrer) |
| **Email Notifications** | Medium | 6h | Welcome email, new signup alerts, confirmation |
| **Publish/Unpublish** | Low | 3h | Toggle visibility, generate shareable URL |

**Total MVP: ~77 hours (~2 weeks @ full-time)**

### Nice-to-Have (Post-MVP)
| Feature | Complexity | Notes |
|---------|-----------|-------|
| A/B Testing | High | Split traffic, conversion tracking |
| Analytics Dashboard | Medium | Charts, traffic sources, conversion funnel |
| Payment Integration | High | Stripe for paid tiers |
| Template Library | Medium | Pre-built landing templates |
| Team Collaboration | Medium | Multi-user projects, roles |
| Custom CSS Injection | Low | Power-user feature |

---

## 3. API Integrations

### Required Integrations

| Service | Purpose | Complexity | Cost (MVP) |
|---------|---------|------------|------------|
| **Resend** | Transactional email | Low | Free (3k/mo) → $20/mo |
| **Stripe** | Future payments + billing | Medium | Transaction fees only |
| **Vercel Analytics** | Web vitals + basic stats | Low | Free tier |
| **Cloudflare** | DNS + Custom domains | Medium | Free tier sufficient |

### API Keys & Env Vars Required
```
# Database
DATABASE_URL=
DIRECT_URL=

# Auth
AUTH_SECRET=
AUTH_GOOGLE_ID=
AUTH_GOOGLE_SECRET=
AUTH_GITHUB_ID=
AUTH_GITHUB_SECRET=

# Email
RESEND_API_KEY=
RESEND_FROM_EMAIL=

# Storage
R2_ACCESS_KEY_ID=
R2_SECRET_ACCESS_KEY=
R2_BUCKET_NAME=
R2_PUBLIC_URL=

# Cache
UPSTASH_REDIS_REST_URL=
UPSTASH_REDIS_REST_TOKEN=

# Optional: Stripe (for later)
STRIPE_SECRET_KEY=
STRIPE_WEBHOOK_SECRET=
STRIPE_PRICE_ID=
```

---

## 4. Sprint Plans

### Sprint 1: Foundation + Core Builder (Week 1)
**Goal:** Working auth + dashboard + basic landing builder

| Day | Tasks | Deliverable |
|-----|-------|-------------|
| Mon | Setup repo, auth system, database schema | Login/signup working |
| Tue | Project CRUD, dashboard UI | Create/manage projects |
| Wed | Landing page builder scaffold, dnd-kit setup | Draggable canvas |
| Thu | 5 base components (Hero, Features, CTA, Pricing, Footer) | Component library |
| Fri | Theme system, live preview | Styled pages, preview mode |
| Sat* | Polish, bug fixes, deploy to staging | Staging environment live |
| Sun* | Review, plan Week 2 | — |

**Week 1 Deliverables:**
- [ ] Authentication flow complete
- [ ] User can create project
- [ ] Basic landing page builder functional
- [ ] 5 core components working
- [ ] Theme switching implemented
- [ ] Staging deployment live

### Sprint 2: Waitlist + Polish + Launch (Week 2)
**Goal:** Waitlist system live, custom domains, production-ready

| Day | Tasks | Deliverable |
|-----|-------|-------------|
| Mon | Waitlist form API + embed | Form submission working |
| Tue | Waitlist dashboard + export | Admin view for signups |
| Wed | Email integration (Resend) | Welcome/notification emails |
| Thu | Custom domain setup + DNS automation | User can add custom domain |
| Fri | Publish/unpublish flow, public pages | Live landing pages accessible |
| Sat* | End-to-end testing, performance optimization | Production-ready |
| Sun* | Deploy to production, soft launch | 🚀 LIVE |

**Week 2 Deliverables:**
- [ ] Waitlist form embeddable
- [ ] Email notifications sending
- [ ] Custom domains working (SSL)
- [ ] Public pages accessible
- [ ] Production deployment
- [ ] Soft launch ready

---

## 5. Database Schema (Prisma)

```prisma
model User {
  id            String    @id @default(cuid())
  email         String    @unique
  name          String?
  image         String?
  createdAt     DateTime  @default(now())
  updatedAt     DateTime  @updatedAt
  projects      Project[]
  accounts      Account[]
  sessions      Session[]
}

model Project {
  id            String    @id @default(cuid())
  name          String
  slug          String    @unique
  userId        String
  user          User      @relation(fields: [userId], references: [id])
  status        String    @default("draft") // draft, published, archived
  theme         String    @default("default")
  customDomain  String?   @unique
  isCustomDomainVerified Boolean @default(false)
  content       Json      // Landing page blocks array
  createdAt     DateTime  @default(now())
  updatedAt     DateTime  @updatedAt
  waitlist      WaitlistEntry[]
}

model WaitlistEntry {
  id            String    @id @default(cuid())
  projectId     String
  project       Project   @relation(fields: [projectId], references: [id], onDelete: Cascade)
  email         String
  name          String?
  referrer      String?
  utmSource     String?
  utmMedium     String?
  utmCampaign   String?
  verified      Boolean   @default(false)
  createdAt     DateTime  @default(now())
  
  @@unique([projectId, email])
  @@index([projectId])
}

// NextAuth models omitted for brevity
```

---

## 6. Risk Assessment & Mitigation

| Risk | Impact | Mitigation |
|------|--------|------------|
| Custom DNS delays | High | Use Vercel domains as fallback; document 24-48h TTL |
| Email deliverability | Medium | Use Resend + domain verification; warm up IP |
| DND complexity | Medium | Start with 3 components; add more post-MVP |
| Scope creep | High | Strict 2-week cutoff; parking lot for extras |

---

## 7. Success Metrics (Technical)

- [ ] Page load < 2s (Lighthouse 90+)
- [ ] Form submission < 500ms
- [ ] 99.9% uptime (Vercel edge)
- [ ] Zero P0 bugs at launch
- [ ] Mobile-responsive all pages

---

## 8. Post-MVP Roadmap

| Phase | Timeline | Features |
|-------|----------|----------|
| **v1.1** | Week 3 | Templates library, analytics dashboard |
| **v1.2** | Week 4 | A/B testing, conversion tracking |
| **v2.0** | Month 2 | Stripe billing, team seats, API access |

---

**Ready to execute. Let's ship.** 🚀

— Tim
