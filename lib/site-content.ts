// Presentation copy for the homepage. Facts about Arthur's career live in profile-data.ts.

export const heroQuestions = [
  "What is Arthur building?",
  "How deep is his backend?",
  "His biggest performance win?",
];

export type InterestCard = {
  id: string;
  number: string;
  title: string;
  caption: string;
  icon: "bike" | "cpu" | "trophy";
  /** Drop a photo into /public/interests and set this to show it behind the card. */
  image?: { src: string; alt: string };
};
export const interestCards: InterestCard[] = [
  {
    id: "riding",
    number: "01",
    title: "The long way home.",
    caption: "Road biking & getting outside",
    icon: "bike",
  },
  {
    id: "experiments",
    number: "02",
    title: "One more experiment.",
    caption: "AI, blockchain & side projects",
    icon: "cpu",
  },
  {
    id: "competition",
    number: "03",
    title: "A competitive streak.",
    caption: "Hockey, basketball & gaming",
    icon: "trophy",
  },
];
