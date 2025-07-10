export default function LoadingSpinner() {
  return (
    <div className="min-h-screen flex items-center justify-center pt-24 pb-12 px-2">
      <div className="text-center">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-purple-500 mx-auto mb-4"></div>
        <p className="text-white">Loading...</p>
      </div>
    </div>
  );
} 