"use client";

import { useState } from "react";
import { scoreColor, formatMoney } from "@/lib/api";

// Placeholder quiz data -- will be populated from API when data is loaded
const SAMPLE_QUESTIONS = [
  {
    politician: "Nancy Pelosi",
    bioguide_id: "P000197",
    state: "CA",
    party: "Democrat",
    options: ["Big Tech", "Health Professionals", "Real Estate", "Defense"],
    correct: 1,
    actual: "Health Professionals",
    amount: "$1.2M",
  },
  {
    politician: "Ted Cruz",
    bioguide_id: "C001098",
    state: "TX",
    party: "Republican",
    options: ["Oil & Gas", "Lawyers", "Finance", "Telecom"],
    correct: 0,
    actual: "Oil & Gas",
    amount: "$3.8M",
  },
  {
    politician: "Mitch McConnell",
    bioguide_id: "M000355",
    state: "KY",
    party: "Republican",
    options: ["Pharmaceuticals", "Coal Mining", "Finance", "Defense"],
    correct: 2,
    actual: "Finance, Insurance & Real Estate",
    amount: "$5.1M",
  },
];

export default function QuizPage() {
  const [currentQ, setCurrentQ] = useState(0);
  const [selected, setSelected] = useState<number | null>(null);
  const [score, setScore] = useState(0);
  const [answered, setAnswered] = useState(false);
  const [finished, setFinished] = useState(false);

  const question = SAMPLE_QUESTIONS[currentQ];

  function handleSelect(idx: number) {
    if (answered) return;
    setSelected(idx);
    setAnswered(true);
    if (idx === question.correct) {
      setScore((s) => s + 1);
    }
  }

  function nextQuestion() {
    if (currentQ + 1 >= SAMPLE_QUESTIONS.length) {
      setFinished(true);
    } else {
      setCurrentQ((q) => q + 1);
      setSelected(null);
      setAnswered(false);
    }
  }

  if (finished) {
    const pct = Math.round((score / SAMPLE_QUESTIONS.length) * 100);
    return (
      <div className="max-w-2xl mx-auto px-6 py-24 text-center">
        <h1 className="text-4xl font-black mb-4">Results</h1>
        <div className={`text-7xl font-black mb-4 ${scoreColor(pct)}`}>
          {score}/{SAMPLE_QUESTIONS.length}
        </div>
        <p className="text-xl text-neutral-400 mb-8">
          You got {pct}% right. You know{" "}
          {pct >= 70
            ? "more about corruption than most."
            : pct >= 40
            ? "a fair amount about who's buying Congress."
            : "less than you thought about who funds your politicians."}
        </p>
        <button
          onClick={() => {
            setCurrentQ(0);
            setSelected(null);
            setAnswered(false);
            setScore(0);
            setFinished(false);
          }}
          className="px-8 py-3 bg-red-600 hover:bg-red-500 rounded-xl font-medium transition-colors"
        >
          Play Again
        </button>
      </div>
    );
  }

  return (
    <div className="max-w-2xl mx-auto px-6 py-16">
      <div className="text-sm text-neutral-500 mb-2">
        Question {currentQ + 1} of {SAMPLE_QUESTIONS.length}
      </div>

      <h1 className="text-3xl font-black mb-2">Guess Who Bought Them</h1>

      <div className="bg-neutral-900 border border-neutral-800 rounded-xl p-8 mt-8">
        <div className="text-center mb-8">
          <div className="text-2xl font-bold">{question.politician}</div>
          <div className="text-neutral-400 mt-1">
            ({question.party[0]}) {question.state}
          </div>
          <div className="mt-4 text-neutral-500">
            Which industry gave this politician the most money?
          </div>
        </div>

        <div className="grid grid-cols-2 gap-3">
          {question.options.map((option, i) => {
            let classes =
              "p-4 rounded-lg border-2 font-medium text-center cursor-pointer transition-all ";

            if (!answered) {
              classes +=
                "border-neutral-700 hover:border-neutral-500 bg-neutral-800/50";
            } else if (i === question.correct) {
              classes += "border-green-500 bg-green-500/10 text-green-400";
            } else if (i === selected) {
              classes += "border-red-500 bg-red-500/10 text-red-400";
            } else {
              classes += "border-neutral-800 bg-neutral-900 text-neutral-600";
            }

            return (
              <button
                key={i}
                onClick={() => handleSelect(i)}
                className={classes}
                disabled={answered}
              >
                {option}
              </button>
            );
          })}
        </div>

        {answered && (
          <div className="mt-6 text-center">
            <div className="text-sm text-neutral-400">
              {selected === question.correct ? (
                <span className="text-green-400 font-bold">Correct!</span>
              ) : (
                <span className="text-red-400 font-bold">Wrong!</span>
              )}{" "}
              {question.politician}&apos;s top industry donor is{" "}
              <strong className="text-neutral-200">{question.actual}</strong>{" "}
              at {question.amount}.
            </div>
            <button
              onClick={nextQuestion}
              className="mt-4 px-6 py-2 bg-red-600 hover:bg-red-500 rounded-lg font-medium transition-colors"
            >
              {currentQ + 1 >= SAMPLE_QUESTIONS.length
                ? "See Results"
                : "Next Question"}
            </button>
          </div>
        )}
      </div>

      <div className="mt-4 text-center text-sm text-neutral-600">
        Score: {score}/{currentQ + (answered ? 1 : 0)}
      </div>
    </div>
  );
}
