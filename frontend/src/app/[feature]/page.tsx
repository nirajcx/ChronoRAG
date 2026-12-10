import { notFound } from "next/navigation";
import { features } from "@/lib/navigation";
export function generateStaticParams() {
  return Object.keys(features)
    .filter((feature) => feature !== "students")
    .map((feature) => ({ feature }));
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
      <h1 className="text-[clamp(32px,4vw,54px)] leading-[1.1] font-semibold tracking-[-0.055em]">
        {features[feature as keyof typeof features]}
      </h1>
      <section className="mt-8 rounded-[14px] border border-line bg-panel p-[clamp(18px,3vw,36px)]">
        <h2 className="text-[22px] font-semibold tracking-[-0.035em]">
          Planned feature
        </h2>
        <p className="mt-[5px] text-sm text-muted">
          This area is scheduled for a later development phase.
        </p>
      </section>
    </>
  );
}
