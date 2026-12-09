import { notFound } from "next/navigation";
import { features } from "@/lib/navigation";
export function generateStaticParams() {
  return Object.keys(features).map((feature) => ({ feature }));
}
export default async function Feature({
  params,
}: {
  params: Promise<{ feature: string }>;
}) {
  const { feature } = await params;
  if (!Object.hasOwn(features, feature)) notFound();
  return (
    <>
      <h1>{features[feature as keyof typeof features]}</h1>
      <section>
        <h2>Planned feature</h2>
        <p>This area is scheduled for a later development phase.</p>
      </section>
    </>
  );
}
