import { readFile } from "node:fs/promises";

import { Files } from "files-sdk";
import { neon } from "files-sdk/neon";

const bucket = "uploads";
const objectKey = "verification/neon-storage-test.txt";
const localPath = new URL("./fixtures/neon-storage-test.txt", import.meta.url);
const expectedContents = await readFile(localPath, "utf8");

const files = new Files({ adapter: neon({ bucket }) });

await files.upload(objectKey, expectedContents, { contentType: "text/plain" });
const listing = await files.list({ prefix: "verification/" });
const downloaded = await files.download(objectKey);
const actualContents = await downloaded.text();

if (!listing.items.some((item) => item.key === objectKey)) {
  throw new Error(`Uploaded object was not returned by list(): ${objectKey}`);
}
if (actualContents !== expectedContents) {
  throw new Error("Downloaded contents do not match the uploaded file.");
}

console.log(`Bucket: ${bucket}`);
console.log(`Uploaded: ${objectKey}`);
console.log(`Listed: ${listing.items.map((item) => item.key).join(", ")}`);
console.log(`Downloaded contents: ${actualContents.trim()}`);
console.log("Verification: upload, list, and download all passed");
