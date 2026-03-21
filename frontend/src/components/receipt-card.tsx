import { formatMoney, scoreColor } from "@/lib/api";

interface ReceiptCardProps {
  name: string;
  party: string;
  state: string;
  district: string | null;
  chamber: string;
  lineItems: { industry: string; amount: number }[];
  total: number;
  payToPlayScore: number | null;
}

export function ReceiptCard({
  name,
  party,
  state,
  district,
  chamber,
  lineItems,
  total,
  payToPlayScore,
}: ReceiptCardProps) {
  const partyLetter =
    party === "Republican" ? "R" : party === "Democrat" ? "D" : "I";
  const location = chamber === "senate" ? state : `${state}-${district}`;

  return (
    <div className="bg-neutral-900 border border-neutral-700 rounded-lg p-6 max-w-md mx-auto font-mono text-sm">
      {/* Header */}
      <div className="text-center border-b border-neutral-700 pb-4 mb-4">
        <div className="text-xs text-neutral-500 uppercase tracking-widest">
          Campaign Finance Receipt
        </div>
        <div className="text-lg font-bold mt-2">{name}</div>
        <div className="text-neutral-400">
          ({partyLetter}) {location} -- {chamber === "senate" ? "Senator" : "Representative"}
        </div>
      </div>

      {/* Line items */}
      <div className="space-y-2 mb-4">
        {lineItems.map((item, i) => (
          <div key={i} className="flex justify-between">
            <span className="text-neutral-300 truncate mr-4">
              {item.industry}
            </span>
            <span className="text-neutral-100 tabular-nums whitespace-nowrap">
              {formatMoney(item.amount)}
            </span>
          </div>
        ))}
      </div>

      {/* Total */}
      <div className="border-t border-neutral-700 pt-3 flex justify-between font-bold text-base">
        <span>TOTAL</span>
        <span>{formatMoney(total)}</span>
      </div>

      {/* Pay to Play Score */}
      {payToPlayScore !== null && (
        <div className="mt-4 pt-3 border-t border-dashed border-neutral-700 text-center">
          <div className="text-xs text-neutral-500 uppercase tracking-wider">
            Pay to Play Score
          </div>
          <div className={`text-3xl font-bold mt-1 ${scoreColor(payToPlayScore)}`}>
            {Math.round(payToPlayScore)}%
          </div>
        </div>
      )}

      {/* Footer */}
      <div className="mt-4 pt-3 border-t border-neutral-800 text-center text-xs text-neutral-600">
        Data from OpenSecrets.org & FEC | SPONSORED
      </div>
    </div>
  );
}
