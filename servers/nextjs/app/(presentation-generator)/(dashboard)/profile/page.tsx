import Link from "next/link";
import { CalendarDays, LockKeyhole, Settings, ShieldCheck, UserRound } from "lucide-react";

import LogoutButton from "@/components/Auth/LogoutButton";
import { getServerAuthStatus } from "@/utils/serverAuth";

export const metadata = {
  title: "Profile | Presenton",
  description: "Manage your Presenton account profile",
};

export default async function ProfilePage() {
  const authStatus = await getServerAuthStatus();
  const username = authStatus.username || "Presenton user";
  const initial = username.trim().charAt(0).toUpperCase() || "P";

  return (
    <main className="min-h-screen bg-white px-5 py-8 font-syne sm:px-10 lg:px-14">
      <div className="mx-auto flex w-full max-w-5xl flex-col gap-8">
        <header className="flex flex-col gap-5 border-b border-[#E1E1E5] pb-8 sm:flex-row sm:items-center sm:justify-between">
          <div className="flex items-center gap-4">
            <div className="flex h-16 w-16 shrink-0 items-center justify-center rounded-full bg-[#7C51F8] text-2xl font-semibold text-white">
              {initial}
            </div>
            <div>
              <p className="text-xs font-semibold uppercase tracking-[0.14em] text-[#7A5AF8]">
                Personal page
              </p>
              <h1 className="mt-1 text-3xl font-semibold leading-tight text-[#010100]">
                {username}
              </h1>
              <p className="mt-2 text-sm text-[#494A4D]">
                Manage this deployment account and session access.
              </p>
            </div>
          </div>

          <LogoutButton className="inline-flex h-10 items-center justify-center gap-2 rounded-md border border-[#E1E1E5] bg-white px-4 text-sm font-semibold text-[#101323] transition hover:bg-[#F6F6F9] disabled:cursor-not-allowed disabled:opacity-60" />
        </header>

        <section className="grid gap-4 md:grid-cols-3">
          <div className="rounded-lg border border-[#E1E1E5] bg-[#F8F8FB] p-5">
            <UserRound className="h-5 w-5 text-[#5146E5]" />
            <p className="mt-4 text-xs font-semibold uppercase tracking-[0.12em] text-[#6B7280]">
              Name
            </p>
            <p className="mt-2 break-words text-lg font-semibold text-[#101323]">{username}</p>
          </div>

          <div className="rounded-lg border border-[#E1E1E5] bg-[#F8F8FB] p-5">
            <ShieldCheck className="h-5 w-5 text-[#178C5F]" />
            <p className="mt-4 text-xs font-semibold uppercase tracking-[0.12em] text-[#6B7280]">
              Session
            </p>
            <p className="mt-2 text-lg font-semibold text-[#101323]">
              {authStatus.authenticated ? "Signed in" : "Not signed in"}
            </p>
          </div>

          <div className="rounded-lg border border-[#E1E1E5] bg-[#F8F8FB] p-5">
            <CalendarDays className="h-5 w-5 text-[#B7791F]" />
            <p className="mt-4 text-xs font-semibold uppercase tracking-[0.12em] text-[#6B7280]">
              Account type
            </p>
            <p className="mt-2 text-lg font-semibold text-[#101323]">Local admin</p>
          </div>
        </section>

        <section className="grid gap-5 lg:grid-cols-2">
          <div className="rounded-lg border border-[#E1E1E5] p-6">
            <div className="flex items-center gap-3">
              <LockKeyhole className="h-5 w-5 text-[#5146E5]" />
              <h2 className="text-lg font-semibold text-[#101323]">Access</h2>
            </div>
            <p className="mt-4 text-sm leading-6 text-[#494A4D]">
              Presenton uses your current session name for data lookup and relies on your external
              auth system for credential checks. Sign out when you are done on a shared machine.
            </p>
          </div>

          <div className="rounded-lg border border-[#E1E1E5] p-6">
            <div className="flex items-center gap-3">
              <Settings className="h-5 w-5 text-[#5146E5]" />
              <h2 className="text-lg font-semibold text-[#101323]">Settings</h2>
            </div>
            <p className="mt-4 text-sm leading-6 text-[#494A4D]">
              Configure model providers, privacy, and export options from the settings area.
            </p>
            <Link
              href="/settings"
              className="mt-5 inline-flex h-10 items-center justify-center rounded-md bg-[#101323] px-4 text-sm font-semibold text-white transition hover:bg-[#262A3D]"
            >
              Open settings
            </Link>
          </div>
        </section>
      </div>
    </main>
  );
}
