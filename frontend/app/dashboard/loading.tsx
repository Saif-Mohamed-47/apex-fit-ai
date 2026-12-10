export default function Loading() {
  return (
    <div className="p-6 sm:p-8 animate-pulse space-y-5 bg-white min-h-screen">
      <div className="h-8 w-48 bg-[#F4F4F5] rounded-lg" />
      <div className="h-40 bg-[#F4F4F5] rounded-2xl border border-[#E9E9EB]" />
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
        <div className="h-28 bg-[#F4F4F5] rounded-2xl border border-[#E9E9EB]" />
        <div className="h-28 bg-[#F4F4F5] rounded-2xl border border-[#E9E9EB]" />
      </div>
      <div className="h-56 bg-[#F4F4F5] rounded-2xl border border-[#E9E9EB]" />
    </div>
  );
}
