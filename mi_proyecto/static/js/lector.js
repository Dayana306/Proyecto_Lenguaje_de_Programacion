(() => {
  "use strict";

  const viewer = document.querySelector("[data-epub-viewer]");
  if (!viewer) return;

  const content = viewer.querySelector("[data-epub-content]");
  const position = viewer.querySelector("[data-epub-position]");
  const previous = viewer.querySelector("[data-epub-prev]");
  const next = viewer.querySelector("[data-epub-next]");
  const errorOutput = viewer.querySelector("[data-epub-error]");
  let chapters = [];
  let currentChapter = 0;

  function showError(message) {
    errorOutput.hidden = false;
    errorOutput.textContent = message;
    position.textContent = "No se pudo abrir el libro";
  }

  function normalizePath(path) {
    const parts = [];
    path.split("/").forEach(part => {
      if (!part || part === ".") return;
      if (part === "..") parts.pop();
      else parts.push(part);
    });
    return parts.join("/");
  }

  function resolvePath(basePath, relativePath) {
    const decoded = decodeURIComponent(relativePath.split("#", 1)[0].split("?", 1)[0]);
    return normalizePath(`${basePath}/${decoded}`);
  }

  async function readZipEntry(bytes, entries, path) {
    const entry = entries.get(path);
    if (!entry) throw new Error(`No se encontró ${path} dentro del EPUB.`);
    const view = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
    const nameLength = view.getUint16(entry.offset + 26, true);
    const extraLength = view.getUint16(entry.offset + 28, true);
    const start = entry.offset + 30 + nameLength + extraLength;
    const compressed = bytes.slice(start, start + entry.compressedSize);
    if (entry.method === 0) return compressed;
    if (entry.method !== 8 || !window.DecompressionStream) {
      throw new Error("Este navegador no puede descomprimir este archivo EPUB.");
    }
    const stream = new Blob([compressed]).stream().pipeThrough(
      new DecompressionStream("deflate-raw")
    );
    return new Uint8Array(await new Response(stream).arrayBuffer());
  }

  function parseXml(bytes) {
    const document = new DOMParser().parseFromString(
      new TextDecoder().decode(bytes),
      "application/xml"
    );
    if (document.querySelector("parsererror")) {
      throw new Error("El archivo EPUB contiene un documento XML inválido.");
    }
    return document;
  }

  function safeChapterNodes(body) {
    const nodes = Array.from(body.childNodes).map(node => document.importNode(node, true));
    const wrapper = document.createElement("div");
    wrapper.replaceChildren(...nodes);
    wrapper.querySelectorAll("script,style,link,iframe,object,embed,form,svg,math").forEach(
      node => node.remove()
    );
    wrapper.querySelectorAll("*").forEach(node => {
      Array.from(node.attributes).forEach(attribute => {
        const name = attribute.name.toLowerCase();
        const value = attribute.value.trim().toLowerCase();
        if (name.startsWith("on") || name === "style" ||
            ["href", "src", "xlink:href"].includes(name) &&
            (value.startsWith("javascript:") || value.startsWith("data:") ||
             value.startsWith("http:") || value.startsWith("https:") ||
             value.startsWith("//"))) {
          node.removeAttribute(attribute.name);
        }
      });
    });
    return Array.from(wrapper.childNodes);
  }

  async function showChapter(index) {
    currentChapter = index;
    const chapter = chapters[index];
    const chapterDocument = parseXml(await readZipEntry(
      chapter.bytes,
      chapter.entries,
      chapter.path
    ));
    const body = chapterDocument.getElementsByTagNameNS("*", "body")[0] ||
      chapterDocument.querySelector("body");
    if (!body) throw new Error("No se encontró contenido legible en este capítulo.");
    content.replaceChildren(...safeChapterNodes(body));
    position.textContent = `Capítulo ${index + 1} de ${chapters.length}`;
    previous.disabled = index === 0;
    next.disabled = index === chapters.length - 1;
  }

  function findEntries(bytes) {
    const view = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
    const minimumOffset = Math.max(0, bytes.length - 65557);
    let endOffset = -1;
    for (let offset = bytes.length - 22; offset >= minimumOffset; offset -= 1) {
      if (view.getUint32(offset, true) === 0x06054b50) {
        endOffset = offset;
        break;
      }
    }
    if (endOffset < 0) throw new Error("El archivo seleccionado no es un EPUB válido.");

    const totalEntries = view.getUint16(endOffset + 10, true);
    let cursor = view.getUint32(endOffset + 16, true);
    const entries = new Map();
    const decoder = new TextDecoder();
    for (let index = 0; index < totalEntries; index += 1) {
      if (view.getUint32(cursor, true) !== 0x02014b50) {
        throw new Error("No se pudo leer el índice del archivo EPUB.");
      }
      const method = view.getUint16(cursor + 10, true);
      const compressedSize = view.getUint32(cursor + 20, true);
      const nameLength = view.getUint16(cursor + 28, true);
      const extraLength = view.getUint16(cursor + 30, true);
      const commentLength = view.getUint16(cursor + 32, true);
      const localOffset = view.getUint32(cursor + 42, true);
      const nameStart = cursor + 46;
      const name = decoder.decode(bytes.slice(nameStart, nameStart + nameLength));
      entries.set(name, { method, compressedSize, offset: localOffset });
      cursor = nameStart + nameLength + extraLength + commentLength;
    }
    return entries;
  }

  async function openEpub() {
    try {
      const response = await fetch(viewer.dataset.epubUrl);
      if (!response.ok) throw new Error("No se pudo descargar el archivo EPUB.");
      const bytes = new Uint8Array(await response.arrayBuffer());
      const entries = findEntries(bytes);
      const container = parseXml(await readZipEntry(bytes, entries, "META-INF/container.xml"));
      const packagePath = container.querySelector("rootfile")?.getAttribute("full-path");
      if (!packagePath) throw new Error("El EPUB no indica dónde está su índice.");
      const packageDocument = parseXml(await readZipEntry(bytes, entries, packagePath));
      const manifest = new Map(
        Array.from(packageDocument.getElementsByTagNameNS("*", "item")).map(item => [
          item.getAttribute("id"),
          item.getAttribute("href"),
        ])
      );
      const packageDirectory = packagePath.split("/").slice(0, -1).join("/");
      const itemReferences = Array.from(
        packageDocument.getElementsByTagNameNS("*", "itemref")
      );
      chapters = itemReferences.map(item => {
        const href = manifest.get(item.getAttribute("idref"));
        if (!href) return null;
        return {
          bytes,
          entries,
          path: resolvePath(packageDirectory, href),
        };
      }).filter(Boolean);
      if (!chapters.length) throw new Error("El EPUB no contiene capítulos para mostrar.");
      await showChapter(0);
    } catch (error) {
      showError(error instanceof Error ? error.message : "No se pudo abrir el archivo EPUB.");
    }
  }

  previous.addEventListener("click", () => {
    if (currentChapter > 0) showChapter(currentChapter - 1).catch(error => showError(error.message));
  });
  next.addEventListener("click", () => {
    if (currentChapter < chapters.length - 1) showChapter(currentChapter + 1).catch(error => showError(error.message));
  });
  openEpub();
})();
