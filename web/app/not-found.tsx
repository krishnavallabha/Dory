import Link from "next/link";

export default function NotFound() {
  return (
    <main>
      <h1>Not found</h1>
      <p className="sub">There is nothing at this address.</p>
      <Link href="/" className="open">Back to your shelves</Link>
    </main>
  );
}
