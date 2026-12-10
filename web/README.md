## Password

The website asks for a password before it shows anything. Put these two lines in `web/.env.local` (not committed):

```
DORY_WEB_PASSWORD=choose-a-long-password
DORY_SESSION_SECRET=at-least-32-random-characters
```

Make the secret with `node -e "console.log(require('crypto').randomBytes(32).toString('hex'))"`. It only signs the login cookie, so you never type it.

- With no password set, `npm run dev` stays open as before (laptop only). A production build (`npm run build` then `npm start`) refuses to serve and says what is missing.
- Logging in lasts 7 days, or until Log out. After 5 wrong tries the form waits 30 seconds, doubling each time up to 15 minutes. Restarting the website resets that count.
- The cookie is marked secure in production, so over a tunnel use `https`.
- Checks: `node --test lib/session.test.ts`.
This is a [Next.js](https://nextjs.org) project bootstrapped with [`create-next-app`](https://nextjs.org/docs/app/api-reference/cli/create-next-app).

## Getting Started

First, run the development server:

```bash
npm run dev
# or
yarn dev
# or
pnpm dev
# or
bun dev
```

Open [http://localhost:3000](http://localhost:3000) with your browser to see the result.

You can start editing the page by modifying `app/page.tsx`. The page auto-updates as you edit the file.

This project uses [`next/font`](https://nextjs.org/docs/app/building-your-application/optimizing/fonts) to automatically optimize and load [Geist](https://vercel.com/font), a new font family for Vercel.

## Learn More

To learn more about Next.js, take a look at the following resources:

- [Next.js Documentation](https://nextjs.org/docs) - learn about Next.js features and API.
- [Learn Next.js](https://nextjs.org/learn) - an interactive Next.js tutorial.

You can check out [the Next.js GitHub repository](https://github.com/vercel/next.js) - your feedback and contributions are welcome!

## Deploy on Vercel

The easiest way to deploy your Next.js app is to use the [Vercel Platform](https://vercel.com/new?utm_medium=default-template&filter=next.js&utm_source=create-next-app&utm_campaign=create-next-app-readme) from the creators of Next.js.

Check out our [Next.js deployment documentation](https://nextjs.org/docs/app/building-your-application/deploying) for more details.
