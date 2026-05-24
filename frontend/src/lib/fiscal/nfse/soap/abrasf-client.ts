export async function callAbrasfSoap(url: string, envelope: string) {
  const response = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "text/xml;charset=UTF-8" },
    body: envelope,
  });

  return response.text();
}
