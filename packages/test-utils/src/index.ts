export async function waitForHealth(url: string, attempts = 40, delayMs = 1000) {
  for (let index = 0; index < attempts; index += 1) {
    try {
      const response = await fetch(url);
      if (response.ok) {
        return true;
      }
    } catch (_error) {
      // ignore until next attempt
    }
    await new Promise((resolve) => setTimeout(resolve, delayMs));
  }
  throw new Error(`Service did not become healthy: ${url}`);
}
