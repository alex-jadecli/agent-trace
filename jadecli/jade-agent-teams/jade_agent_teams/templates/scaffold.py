"""
Project scaffolding -- generates a ready-to-deploy Next.js + Neon + Vercel
project with GitHub Actions CI. This is the "2-click setup" entry point.

Click 1: `jade-team init`       -- generates the project
Click 2: `jade-team deploy`     -- pushes to GitHub + Vercel + Neon
"""

from __future__ import annotations

import json
from pathlib import Path
from textwrap import dedent

from jade_agent_teams.core.config import TeamConfig


def scaffold_project(config: TeamConfig, output_dir: Path | None = None) -> Path:
    """
    Generate a complete Next.js + Prisma + Neon project skeleton.

    Returns the output directory.
    """
    out = output_dir or Path(config.project_dir) / config.project_name
    out.mkdir(parents=True, exist_ok=True)

    _write_package_json(out, config)
    _write_tsconfig(out)
    _write_prisma_schema(out, config)
    _write_env_example(out)
    _write_next_config(out)
    _write_app_layout(out, config)
    _write_app_page(out, config)
    _write_api_health(out)
    _write_github_actions(out)
    _write_vercel_json(out)
    _write_gitignore(out)

    return out


# ---------------------------------------------------------------------------
# File generators
# ---------------------------------------------------------------------------

def _write_package_json(out: Path, config: TeamConfig):
    pkg = {
        "name": config.project_name,
        "version": "0.1.0",
        "private": True,
        "scripts": {
            "dev": "next dev",
            "build": "next build",
            "start": "next start",
            "lint": "next lint",
            "test": "vitest run",
            "test:e2e": "playwright test",
            "db:migrate": "prisma migrate dev",
            "db:push": "prisma db push",
            "db:studio": "prisma studio",
        },
        "dependencies": {
            "next": "^15.0.0",
            "react": "^19.0.0",
            "react-dom": "^19.0.0",
            "@prisma/client": "^6.0.0",
            "@neondatabase/serverless": "^0.10.0",
        },
        "devDependencies": {
            "typescript": "^5.0.0",
            "@types/react": "^19.0.0",
            "@types/node": "^22.0.0",
            "prisma": "^6.0.0",
            "vitest": "^3.0.0",
            "@testing-library/react": "^16.0.0",
            "@playwright/test": "^1.49.0",
            "tailwindcss": "^4.0.0",
        },
    }
    (out / "package.json").write_text(json.dumps(pkg, indent=2) + "\n")


def _write_tsconfig(out: Path):
    tsconfig = {
        "compilerOptions": {
            "target": "ES2022",
            "lib": ["dom", "dom.iterable", "esnext"],
            "allowJs": True,
            "skipLibCheck": True,
            "strict": True,
            "noEmit": True,
            "esModuleInterop": True,
            "module": "esnext",
            "moduleResolution": "bundler",
            "resolveJsonModule": True,
            "isolatedModules": True,
            "jsx": "preserve",
            "incremental": True,
            "plugins": [{"name": "next"}],
            "paths": {"@/*": ["./*"]},
        },
        "include": ["next-env.d.ts", "**/*.ts", "**/*.tsx"],
        "exclude": ["node_modules"],
    }
    (out / "tsconfig.json").write_text(json.dumps(tsconfig, indent=2) + "\n")


def _write_prisma_schema(out: Path, config: TeamConfig):
    prisma_dir = out / "prisma"
    prisma_dir.mkdir(exist_ok=True)

    schema = dedent("""\
        generator client {
          provider = "prisma-client-js"
        }

        datasource db {
          provider  = "postgresql"
          url       = env("DATABASE_URL")
          directUrl = env("DIRECT_DATABASE_URL")
        }

        model User {
          id        String   @id @default(cuid())
          email     String   @unique
          name      String?
          createdAt DateTime @default(now())
          updatedAt DateTime @updatedAt
        }
    """)
    (prisma_dir / "schema.prisma").write_text(schema)


def _write_env_example(out: Path):
    env = dedent("""\
        # Neon Postgres
        DATABASE_URL="postgresql://user:pass@ep-xxx.us-east-2.aws.neon.tech/neondb?sslmode=require"
        DIRECT_DATABASE_URL="postgresql://user:pass@ep-xxx.us-east-2.aws.neon.tech/neondb?sslmode=require"

        # Anthropic
        ANTHROPIC_API_KEY="sk-ant-..."

        # Vercel (optional, for programmatic deploys)
        VERCEL_TOKEN=""
        VERCEL_ORG_ID=""
        VERCEL_PROJECT_ID=""

        # Neon API (optional, for branch management)
        NEON_API_KEY=""
        NEON_PROJECT_ID=""
    """)
    (out / ".env.example").write_text(env)


def _write_next_config(out: Path):
    config = dedent("""\
        import type { NextConfig } from "next";

        const nextConfig: NextConfig = {};

        export default nextConfig;
    """)
    (out / "next.config.ts").write_text(config)


def _write_app_layout(out: Path, config: TeamConfig):
    app_dir = out / "app"
    app_dir.mkdir(exist_ok=True)

    layout = dedent(f"""\
        import type {{ Metadata }} from "next";

        export const metadata: Metadata = {{
          title: "{config.project_name}",
          description: "Built with Jade Agent Teams",
        }};

        export default function RootLayout({{
          children,
        }}: {{
          children: React.ReactNode;
        }}) {{
          return (
            <html lang="en">
              <body>{{children}}</body>
            </html>
          );
        }}
    """)
    (app_dir / "layout.tsx").write_text(layout)


def _write_app_page(out: Path, config: TeamConfig):
    app_dir = out / "app"
    app_dir.mkdir(exist_ok=True)

    page = dedent(f"""\
        export default function Home() {{
          return (
            <main>
              <h1>{config.project_name}</h1>
              <p>Built with Jade Agent Teams</p>
            </main>
          );
        }}
    """)
    (app_dir / "page.tsx").write_text(page)


def _write_api_health(out: Path):
    api_dir = out / "app" / "api" / "health"
    api_dir.mkdir(parents=True, exist_ok=True)

    route = dedent("""\
        import { NextResponse } from "next/server";

        export async function GET() {
          return NextResponse.json({ status: "ok", timestamp: new Date().toISOString() });
        }
    """)
    (api_dir / "route.ts").write_text(route)


def _write_github_actions(out: Path):
    workflows_dir = out / ".github" / "workflows"
    workflows_dir.mkdir(parents=True, exist_ok=True)

    ci = dedent("""\
        name: CI

        on:
          push:
            branches: [main]
          pull_request:
            branches: [main]

        env:
          DATABASE_URL: ${{ secrets.DATABASE_URL }}

        jobs:
          test:
            runs-on: ubuntu-latest
            steps:
              - uses: actions/checkout@v4
              - uses: actions/setup-node@v4
                with:
                  node-version: 22
                  cache: npm
              - run: npm ci
              - run: npx prisma generate
              - run: npm run test
              - run: npm run build

          deploy-preview:
            needs: test
            if: github.event_name == 'pull_request'
            runs-on: ubuntu-latest
            steps:
              - uses: actions/checkout@v4
              - uses: actions/setup-node@v4
                with:
                  node-version: 22
                  cache: npm
              - run: npm ci
              - name: Create Neon branch
                uses: neondatabase/create-branch-action@v5
                with:
                  project_id: ${{ secrets.NEON_PROJECT_ID }}
                  branch_name: preview/pr-${{ github.event.number }}
                  api_key: ${{ secrets.NEON_API_KEY }}
                id: neon
              - name: Deploy to Vercel Preview
                uses: amondnet/vercel-action@v25
                with:
                  vercel-token: ${{ secrets.VERCEL_TOKEN }}
                  vercel-org-id: ${{ secrets.VERCEL_ORG_ID }}
                  vercel-project-id: ${{ secrets.VERCEL_PROJECT_ID }}
                  vercel-args: --build-env DATABASE_URL=${{ steps.neon.outputs.db_url }}

          deploy-production:
            needs: test
            if: github.ref == 'refs/heads/main' && github.event_name == 'push'
            runs-on: ubuntu-latest
            steps:
              - uses: actions/checkout@v4
              - uses: actions/setup-node@v4
                with:
                  node-version: 22
                  cache: npm
              - run: npm ci
              - run: npx prisma migrate deploy
              - name: Deploy to Vercel Production
                uses: amondnet/vercel-action@v25
                with:
                  vercel-token: ${{ secrets.VERCEL_TOKEN }}
                  vercel-org-id: ${{ secrets.VERCEL_ORG_ID }}
                  vercel-project-id: ${{ secrets.VERCEL_PROJECT_ID }}
                  vercel-args: --prod
    """)
    (workflows_dir / "ci.yml").write_text(ci)


def _write_vercel_json(out: Path):
    vercel = {
        "$schema": "https://openapi.vercel.sh/vercel.json",
        "framework": "nextjs",
    }
    (out / "vercel.json").write_text(json.dumps(vercel, indent=2) + "\n")


def _write_gitignore(out: Path):
    gitignore = dedent("""\
        node_modules/
        .next/
        .env
        .env.local
        .vercel/
        mlruns/
        *.tsbuildinfo
        next-env.d.ts
    """)
    (out / ".gitignore").write_text(gitignore)
