"use client";
import { Button } from "@/components/ui/button";

export default function PageError({ retry }: { retry: () => void }) {
  return (
    <section role="alert" className="space-y-4 p-6">
      <h1 className="text-2xl font-semibold">Could not display this page</h1>
      <Button onClick={retry}>Try again</Button>
    </section>
  );
}
