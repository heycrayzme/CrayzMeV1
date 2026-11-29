import type { Metadata } from "next";

import DiscoverPage from "@/app/discover/page";

export const metadata: Metadata = {
  title: "Explore Your 3 CRAYZ Picks",
  description:
    "Personalized Safe Bet, Adjacent, and Wildcard real-world experiences tailored to your constraints in Bengaluru.",
};

export default function ExplorePage() {
  return <DiscoverPage />;
}
