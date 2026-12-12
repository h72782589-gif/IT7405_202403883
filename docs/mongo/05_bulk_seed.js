// ---------------------------------------------------------------------------
// Task 2 - BULK DATA for index / explain() experiments.
//   mongosh --file docs/mongo/05_bulk_seed.js
// Creates 5,000 books and 100,000 loans in library_lab (replaces the small
// sample data from 01_create_and_insert.js). Takes roughly 10-30 seconds.
// ---------------------------------------------------------------------------
const lab = db.getSiblingDB("library_lab");
lab.catalog_book.drop();
lab.catalog_loan.drop();

const categories = ["computing", "technology", "science", "business", "literature", "history", "other"];
const loanStatus = ["returned", "returned", "returned", "issued"];
const base = new Date("2026-06-01T00:00:00Z").getTime();
const pick = (arr) => arr[Math.floor(Math.random() * arr.length)];

const bookIds = [];
const memberIds = [];
for (let i = 0; i < 2000; i++) memberIds.push(new ObjectId());

let batch = [];
for (let i = 0; i < 5000; i++) {
  const id = new ObjectId();
  bookIds.push(id);
  batch.push({
    _id: id, title: "Book " + i, author: "Author " + (i % 400),
    isbn: "978" + String(1000000000 + i), category: pick(categories),
    publication_year: 1990 + (i % 36), total_copies: 1 + (i % 6),
    keywords: ["kw" + (i % 25)], description: "Generated book number " + i,
    created_at: new Date()
  });
  if (batch.length === 1000) { lab.catalog_book.insertMany(batch); batch = []; }
}
if (batch.length) lab.catalog_book.insertMany(batch);

batch = [];
for (let i = 0; i < 100000; i++) {
  const issued = new Date(base + Math.floor(Math.random() * 190) * 86400000);
  const status = pick(loanStatus);
  batch.push({
    book_id: pick(bookIds), member_id: pick(memberIds),
    borrower: { full_name: "Member " + i, email: "member" + i + "@example.com" },
    status: status, issued_at: issued,
    due_at: new Date(issued.getTime() + 14 * 86400000),
    returned_at: status === "returned" ? new Date(issued.getTime() + 5 * 86400000) : null
  });
  if (batch.length === 5000) { lab.catalog_loan.insertMany(batch); batch = []; }
}
if (batch.length) lab.catalog_loan.insertMany(batch);

print("Books:", lab.catalog_book.countDocuments(), " Loans:", lab.catalog_loan.countDocuments());
