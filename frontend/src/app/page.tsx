"use client";

import { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";

export default function Home() {
  const [search, setSearch] = useState("");
  const [zipCode, setZipCode] = useState("");
  const router = useRouter();

  return (
    <div className="flex flex-col">
      {/* Hero */}
      <section className="relative overflow-hidden">
        <div className="absolute inset-0 bg-gradient-to-b from-red-950/20 to-transparent" />
        <div className="max-w-5xl mx-auto px-6 py-24 text-center relative">
          <h1 className="text-5xl md:text-7xl font-black tracking-tight">
            Every politician has a{" "}
            <span className="text-red-500">price tag</span>.
          </h1>
          <p className="mt-6 text-xl text-neutral-400 max-w-2xl mx-auto">
            See which industries fund your elected officials and how that money
            correlates with their votes. The data is public. We just made it
            impossible to ignore.
          </p>

          {/* Search */}
          <div className="mt-12 max-w-xl mx-auto">
            <div className="relative">
              <input
                type="text"
                placeholder="Search by name, state, or zip code..."
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === "Enter" && search.trim()) {
                    router.push(
                      `/leaderboard?search=${encodeURIComponent(search.trim())}`
                    );
                  }
                }}
                className="w-full px-6 py-4 bg-neutral-900 border border-neutral-700 rounded-xl text-lg placeholder:text-neutral-600 focus:outline-none focus:border-red-500/50 focus:ring-1 focus:ring-red-500/50"
              />
              <button
                onClick={() => {
                  if (search.trim()) {
                    router.push(
                      `/leaderboard?search=${encodeURIComponent(search.trim())}`
                    );
                  }
                }}
                className="absolute right-2 top-1/2 -translate-y-1/2 px-6 py-2 bg-red-600 hover:bg-red-500 rounded-lg font-medium transition-colors"
              >
                Look Up
              </button>
            </div>
          </div>

          {/* Quick stats */}
          <div className="mt-16 grid grid-cols-3 gap-8 max-w-lg mx-auto">
            <div>
              <div className="text-3xl font-bold">535</div>
              <div className="text-sm text-neutral-500">Members of Congress</div>
            </div>
            <div>
              <div className="text-3xl font-bold text-red-400">$14B+</div>
              <div className="text-sm text-neutral-500">
                Tracked Contributions
              </div>
            </div>
            <div>
              <div className="text-3xl font-bold">100%</div>
              <div className="text-sm text-neutral-500">Public Data</div>
            </div>
          </div>
        </div>
      </section>

      {/* Features */}
      <section className="border-t border-neutral-800 py-20 px-6">
        <div className="max-w-6xl mx-auto grid md:grid-cols-3 gap-12">
          <Link
            href="/leaderboard"
            className="group p-6 rounded-xl border border-neutral-800 hover:border-red-500/30 transition-colors"
          >
            <div className="text-2xl font-bold mb-3 group-hover:text-red-400 transition-colors">
              The Auction Block
            </div>
            <p className="text-neutral-400">
              Every sitting member of Congress ranked by their Pay to Play
              score. Filter by state, party, or committee. See who votes with
              their donors the most.
            </p>
          </Link>

          <Link
            href="/quiz"
            className="group p-6 rounded-xl border border-neutral-800 hover:border-red-500/30 transition-colors"
          >
            <div className="text-2xl font-bold mb-3 group-hover:text-red-400 transition-colors">
              Guess Who Bought Them
            </div>
            <p className="text-neutral-400">
              Think you know which industries own your politicians? Take the
              quiz and find out. Share your score.
            </p>
          </Link>

          <div className="p-6 rounded-xl border border-neutral-800">
            <div className="text-2xl font-bold mb-3">The Receipt</div>
            <p className="text-neutral-400">
              Enter your zip code to get a shareable receipt card showing
              exactly who paid for your representative. Designed for social
              media.
            </p>
            <div className="mt-4 flex gap-2">
              <input
                type="text"
                placeholder="Zip code"
                maxLength={5}
                value={zipCode}
                onChange={(e) =>
                  setZipCode(e.target.value.replace(/\D/g, "").slice(0, 5))
                }
                className="flex-1 px-3 py-2 bg-neutral-900 border border-neutral-700 rounded-lg text-sm placeholder:text-neutral-600 focus:outline-none focus:border-red-500/50"
              />
              <button className="px-4 py-2 bg-red-600 hover:bg-red-500 rounded-lg text-sm font-medium transition-colors">
                Go
              </button>
            </div>
          </div>
        </div>
      </section>

      {/* How it works */}
      <section className="border-t border-neutral-800 py-20 px-6 bg-neutral-900/30">
        <div className="max-w-4xl mx-auto">
          <h2 className="text-3xl font-bold text-center mb-12">
            How the Pay to Play Score Works
          </h2>
          <div className="grid md:grid-cols-4 gap-8">
            {[
              {
                step: "1",
                title: "Follow the Money",
                desc: "We pull every campaign contribution from FEC records and categorize them by industry.",
              },
              {
                step: "2",
                title: "Track the Lobbying",
                desc: "We identify which bills each industry lobbied for or against using disclosure filings.",
              },
              {
                step: "3",
                title: "Check the Votes",
                desc: "We compare how each politician voted on the bills their donors lobbied on.",
              },
              {
                step: "4",
                title: "Calculate Alignment",
                desc: "The Pay to Play Score = how often a politician votes the way their donors want.",
              },
            ].map((item) => (
              <div key={item.step} className="text-center">
                <div className="w-10 h-10 rounded-full bg-red-500/20 text-red-400 flex items-center justify-center font-bold text-lg mx-auto mb-3">
                  {item.step}
                </div>
                <div className="font-bold mb-2">{item.title}</div>
                <p className="text-sm text-neutral-400">{item.desc}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* CTA */}
      <section className="border-t border-neutral-800 py-16 px-6 text-center">
        <h2 className="text-2xl font-bold mb-4">
          Democracy works better when you can see the receipts.
        </h2>
        <p className="text-neutral-400 mb-8 max-w-xl mx-auto">
          This is a public good. Open source. No ads. No paywall. No
          monetization. Just the data your government already publishes, made
          visceral.
        </p>
        <Link
          href="/leaderboard"
          className="inline-block px-8 py-3 bg-red-600 hover:bg-red-500 rounded-xl font-medium transition-colors"
        >
          See the Leaderboard
        </Link>
      </section>
    </div>
  );
}
