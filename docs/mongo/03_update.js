// ---------------------------------------------------------------------------
// Task 2 - UPDATE and REPLACE.   mongosh --file docs/mongo/03_update.js
// ---------------------------------------------------------------------------
const lab = db.getSiblingDB("library_lab");

print("\n1) updateOne - correct the description of a single book ($set)");
printjson(lab.catalog_book.updateOne(
  { isbn: "9780000000001" },
  { $set: { description: "A practical introduction to Python 3 programming." } }
));

print("\n2) updateOne - buy two more copies ($inc) and add a keyword ($addToSet)");
printjson(lab.catalog_book.updateOne(
  { isbn: "9780000000001" },
  { $inc: { total_copies: 2 }, $addToSet: { keywords: "beginners" } }
));

print("\n3) updateMany - return every issued loan of one member");
printjson(lab.catalog_loan.updateMany(
  { member_id: ObjectId("66b000000000000000000202"), status: "issued" },
  { $set: { status: "returned", returned_at: new Date() } }
));

print("\n4) updateMany - add one copy to every computing book");
printjson(lab.catalog_book.updateMany(
  { category: "computing" },
  { $inc: { total_copies: 1 } }
));

print("\n5) Update an embedded field (dot notation)");
printjson(lab.catalog_loan.updateMany(
  { "borrower.email": "student1@example.com" },
  { $set: { "borrower.full_name": "Demo Student 1" } }
));

print("\n6) replaceOne - replace the whole history book with a revised edition");
printjson(lab.catalog_book.replaceOne(
  { isbn: "9780000000007" },
  {
    title: "A Short History of Bahrain (2nd edition)", author: "Layla Hasan",
    isbn: "9780000000007", category: "history", publication_year: 2025, total_copies: 4,
    keywords: ["bahrain", "history", "revised"], description: "Expanded second edition.",
    created_at: new Date()
  }
));

print("\n7) upsert - create the book if it does not exist");
printjson(lab.catalog_book.updateOne(
  { isbn: "9780000000099" },
  { $setOnInsert: { title: "Cloud Computing Essentials", author: "Hana Saleh", category: "technology",
                    publication_year: 2025, total_copies: 2, keywords: ["cloud"],
                    description: "Cloud service and deployment models.", created_at: new Date() } },
  { upsert: true }
));
