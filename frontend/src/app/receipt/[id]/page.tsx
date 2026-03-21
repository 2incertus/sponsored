"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import { ReceiptCard } from "@/components/receipt-card";

interface ReceiptData {
  receipt: {
    name: string;
    party: string;
    state: string;
    district: string | null;
    chamber: string;
    line_items: { industry: string; amount: number }[];
    total: number;
    pay_to_play_score: number | null;
  };
}

export default function ReceiptPage() {
  const params = useParams<{ id: string }>();
  const [data, setData] = useState<ReceiptData | null>(null);
  const [loading, setLoading] = useState(true);

  const apiBase = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8940";

  useEffect(() => {
    const fetchData = async () => {
      try {
        const res = await fetch(`${apiBase}/api/receipt/${params.id}`);
        if (res.ok) {
          setData(await res.json());
        }
      } catch {
        // API not available
      }
      setLoading(false);
    };
    fetchData();
  }, [params.id, apiBase]);

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-[60vh] text-neutral-500">
        Loading receipt...
      </div>
    );
  }

  if (!data?.receipt) {
    return (
      <div className="flex items-center justify-center min-h-[60vh] text-neutral-500">
        Receipt not found.
      </div>
    );
  }

  const { receipt } = data;

  return (
    <div className="max-w-lg mx-auto px-6 py-16">
      <div className="text-center mb-8">
        <h1 className="text-2xl font-bold">Campaign Finance Receipt</h1>
        <p className="text-neutral-500 mt-1">
          Here is who paid for {receipt.name}.
        </p>
      </div>

      <ReceiptCard
        name={receipt.name}
        party={receipt.party}
        state={receipt.state}
        district={receipt.district}
        chamber={receipt.chamber}
        lineItems={receipt.line_items}
        total={receipt.total}
        payToPlayScore={receipt.pay_to_play_score}
      />

      <div className="text-center mt-8 space-x-4">
        <button className="px-6 py-2 bg-red-600 hover:bg-red-500 rounded-lg text-sm font-medium transition-colors">
          Share on X
        </button>
        <button className="px-6 py-2 bg-neutral-800 hover:bg-neutral-700 rounded-lg text-sm font-medium transition-colors">
          Copy Link
        </button>
      </div>
    </div>
  );
}
