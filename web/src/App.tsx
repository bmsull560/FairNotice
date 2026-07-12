import { useEffect, useState } from "react";

import { AnalyticsDashboard } from "@/components/AnalyticsDashboard";
import { AuthForm } from "@/components/AuthForm";
import { Dashboard } from "@/components/Dashboard";
import { DependencyMap } from "@/components/DependencyMap";
import { FeedbackWidget } from "@/components/FeedbackWidget";
import { NavigatorQueue } from "@/components/NavigatorQueue";
import { PilotEnrollment } from "@/components/PilotEnrollment";
import { ReceiptView } from "@/components/ReceiptView";
import { RuleEditor } from "@/components/RuleEditor";
import { Wizard } from "@/components/Wizard";
import {
  getCurrentUser,
  linkReceiptToAccount,
  listMyReceipts,
  logout,
  type User,
} from "@/lib/auth-api";
import { getReceipts, saveReceipt } from "@/lib/storage";
import type { Receipt } from "@/types";

type View = "dashboard" | "wizard" | "receipt" | "editor" | "queue" | "analytics" | "dependencies" | "enrollment";

function App() {
  const [user, setUser] = useState<User | null>(null);
  const [authLoading, setAuthLoading] = useState(true);
  const [view, setView] = useState<View>("dashboard");
  const [selectedReceipt, setSelectedReceipt] = useState<Receipt | null>(null);
  const [receipts, setReceipts] = useState<Receipt[]>([]);

  async function loadReceipts() {
    const local = getReceipts();
    if (user) {
      // Link any locally stored receipts to the authenticated account.
      for (const receipt of local) {
        if (!receipt.owner_id) {
          try {
            await linkReceiptToAccount(receipt.receipt_id);
          } catch {
            // Receipt may not exist on this server instance; ignore.
          }
        }
      }
      try {
        const serverReceipts = (await listMyReceipts()) as Receipt[];
        // Merge server receipts with local ones, preferring server data.
        const byId = new Map<string, Receipt>();
        for (const r of local) byId.set(r.receipt_id, r);
        for (const r of serverReceipts) byId.set(r.receipt_id, r);
        const merged = Array.from(byId.values());
        setReceipts(merged);
        for (const r of merged) saveReceipt(r);
        return;
      } catch {
        // Fall back to local receipts.
      }
    }
    setReceipts(local);
  }

  useEffect(() => {
    async function init() {
      const current = await getCurrentUser();
      setUser(current);
      setAuthLoading(false);
    }
    init();
  }, []);

  useEffect(() => {
    if (!authLoading) {
      loadReceipts();
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [user, authLoading]);

  function refreshReceipts() {
    loadReceipts();
  }

  function handleSelectReceipt(receipt: Receipt) {
    setSelectedReceipt(receipt);
    setView("receipt");
  }

  function handleNewReceipt() {
    setSelectedReceipt(null);
    setView("wizard");
  }

  async function handleLogout() {
    await logout();
    setUser(null);
    setView("dashboard");
  }

  if (authLoading) {
    return (
      <div className="min-h-screen flex items-center justify-center text-slate-600">
        Loading...
      </div>
    );
  }

  if (!user) {
    return (
      <main className="min-h-screen py-6">
        <AuthForm
          onAuthenticated={(u) => {
            setUser(u);
            setView("dashboard");
          }}
        />
      </main>
    );
  }

  return (
    <main className="min-h-screen py-6">
      <nav className="max-w-5xl mx-auto px-4 pb-4 flex gap-4 items-center">
        <button
          type="button"
          onClick={() => setView("dashboard")}
          className="text-sm text-slate-600 hover:text-trust-blue"
        >
          Dashboard
        </button>
        <button
          type="button"
          onClick={() => setView("queue")}
          className="text-sm text-slate-600 hover:text-trust-blue"
        >
          Navigator Queue
        </button>
        <button
          type="button"
          onClick={() => setView("analytics")}
          className="text-sm text-slate-600 hover:text-trust-blue"
        >
          Analytics
        </button>
        <button
          type="button"
          onClick={() => setView("dependencies")}
          className="text-sm text-slate-600 hover:text-trust-blue"
        >
          Dependencies
        </button>
        <button
          type="button"
          onClick={() => setView("enrollment")}
          className="text-sm text-slate-600 hover:text-trust-blue"
        >
          Pilot Enrollment
        </button>
        <button
          type="button"
          onClick={() => setView("editor")}
          className="text-sm text-slate-600 hover:text-trust-blue"
        >
          Rule Editor
        </button>
        <div className="flex-1" />
        <span className="text-sm text-slate-600">{user.email}</span>
        <button
          type="button"
          onClick={handleLogout}
          className="text-sm text-slate-600 hover:text-urgency-red"
        >
          Log out
        </button>
      </nav>

      {view === "dashboard" && (
        <Dashboard
          receipts={receipts}
          lang={user.privacy_settings.language_preference as "en" | "es"}
          onSelect={handleSelectReceipt}
          onNew={handleNewReceipt}
        />
      )}
      {view === "wizard" && (
        <Wizard
          onViewDashboard={() => {
            refreshReceipts();
            setView("dashboard");
          }}
        />
      )}
      {view === "receipt" && selectedReceipt && (
        <div className="max-w-3xl mx-auto p-4 md:p-8 space-y-6">
          <ReceiptView
            receipt={selectedReceipt}
            lang={user.privacy_settings.language_preference as "en" | "es"}
            onViewAuthorityChain={() => setView("dependencies")}
          />
          <FeedbackWidget
            receiptId={selectedReceipt.receipt_id}
            lang={user.privacy_settings.language_preference as "en" | "es"}
          />
          <div className="flex justify-center">
            <button
              type="button"
              onClick={() => setView("dashboard")}
              className="inline-flex items-center justify-center rounded-md text-sm font-medium h-10 px-4 py-2 border border-input bg-background hover:bg-accent hover:text-accent-foreground focus-ring"
            >
              Back to dashboard
            </button>
          </div>
        </div>
      )}
      {view === "editor" && <RuleEditor />}
      {view === "queue" && <NavigatorQueue />}
      {view === "analytics" && <AnalyticsDashboard lang={user.privacy_settings.language_preference as "en" | "es"} />}
      {view === "dependencies" && (
        <DependencyMap
          lang={user.privacy_settings.language_preference as "en" | "es"}
          receiptId={selectedReceipt?.receipt_id}
        />
      )}
      {view === "enrollment" && (
        <div className="max-w-2xl mx-auto p-4 md:p-8">
          <PilotEnrollment
            stateCode="OH"
            userId={user.user_id}
            lang={user.privacy_settings.language_preference as "en" | "es"}
          />
        </div>
      )}
    </main>
  );
}

export default App;
