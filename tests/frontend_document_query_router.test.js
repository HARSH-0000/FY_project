const test = require("node:test");
const assert = require("node:assert/strict");
const { isDocumentQuery } = require("../frontend/documentQueryRouter.js");

const priorDocumentAnswer = [
    "The report identifies three major risks.",
    "Document Evidence:",
    "ICICSS_IRIUM_Conference_Paper.docx",
    "Pages referenced: Page 1"
].join("\n");

test("routes a new role-of topic to general research after document analysis", () => {
    assert.equal(isDocumentQuery("role of AI in Finance", priorDocumentAnswer), false);
});

test("routes standalone definition questions to general research", () => {
    assert.equal(isDocumentQuery("what are mutual funds?", priorDocumentAnswer), false);
    assert.equal(isDocumentQuery("what is GDP and how is it calculated?", priorDocumentAnswer), false);
    assert.equal(isDocumentQuery("what is the current RBI repo rate?", priorDocumentAnswer), false);
});

test("routes standalone comparisons to general research", () => {
    assert.equal(isDocumentQuery("difference between SEBI and RBI", priorDocumentAnswer), false);
    assert.equal(isDocumentQuery("compare HDFC and ICICI Bank", priorDocumentAnswer), false);
});

test("routes explicit questions about the uploaded document to document analysis", () => {
    assert.equal(isDocumentQuery("what does the uploaded report say about risk?", priorDocumentAnswer), true);
    assert.equal(isDocumentQuery("summarize this document", priorDocumentAnswer), true);
    assert.equal(isDocumentQuery("summarize the PDF", priorDocumentAnswer), true);
    assert.equal(isDocumentQuery("what did the report say?", priorDocumentAnswer), true);
    assert.equal(isDocumentQuery("explain this", priorDocumentAnswer), true);
    assert.equal(isDocumentQuery("explain page 3", priorDocumentAnswer), true);
});

test("routes referential follow-ups to document analysis", () => {
    assert.equal(isDocumentQuery("what about Q2 revenue?", priorDocumentAnswer), true);
    assert.equal(isDocumentQuery("what was revenue in Q2?", priorDocumentAnswer), true);
    assert.equal(isDocumentQuery("what are the key findings?", priorDocumentAnswer), true);
    assert.equal(isDocumentQuery("can you explain that in more detail?", priorDocumentAnswer), true);
    assert.equal(isDocumentQuery("why is that a risk?", priorDocumentAnswer), true);
});

test("does not infer document intent from an active conversation without a document-grounded answer", () => {
    assert.equal(isDocumentQuery("what about Q2 revenue?", "Welcome to Irium."), false);
});

test("an independent question is never forced into document retrieval", () => {
    assert.equal(isDocumentQuery("role of AI in Finance", ""), false);
    assert.equal(isDocumentQuery("what are mutual funds?", ""), false);
});
