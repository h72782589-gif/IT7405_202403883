// ---------------------------------------------------------------------------
// Task 2 - DELETE.   mongosh --file docs/mongo/04_delete.js
// ---------------------------------------------------------------------------
const lab = db.getSiblingDB("library_lab");

print("Before:", lab.catalog_book.countDocuments(), "books,", lab.catalog_loan.countDocuments(), "loans");

print("\n1) deleteOne - remove a single book that was never lent");
printjson(lab.catalog_book.deleteOne({ isbn: "9780000000099" }));

print("\n2) deleteMany - remove all returned loans older than a cut-off date");
printjson(lab.catalog_loan.deleteMany({ status: "returned", returned_at: { $lt: new Date("2026-12-08T00:00:00Z") } }));

print("\n3) Manual cascade - MongoDB has no foreign keys, so delete a book's loans first");
const target = lab.catalog_book.findOne({ isbn: "9780000000002" });
printjson(lab.catalog_loan.deleteMany({ book_id: target._id }));
printjson(lab.catalog_book.deleteOne({ _id: target._id }));
// (Django's on_delete=CASCADE performs exactly these two steps for us.)

print("\nAfter:", lab.catalog_book.countDocuments(), "books,", lab.catalog_loan.countDocuments(), "loans");
