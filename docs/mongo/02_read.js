// ---------------------------------------------------------------------------
// Task 2 - READ.   Run after 01_create_and_insert.js
//   mongosh --file docs/mongo/02_read.js
// ---------------------------------------------------------------------------
const lab = db.getSiblingDB("library_lab");

print("\n1) Equality match - computing books");
printjson(lab.catalog_book.find({ category: "computing" }).toArray());

print("\n2) Field selection (projection) - only title, author and ISBN, hide _id");
printjson(lab.catalog_book.find({}, { title: 1, author: 1, isbn: 1, _id: 0 }).toArray());

print("\n3) Comparison operator - books with at least 3 copies, sorted by copies descending");
printjson(lab.catalog_book.find({ total_copies: { $gte: 3 } }, { title: 1, total_copies: 1, _id: 0 })
  .sort({ total_copies: -1 }).toArray());

print("\n4) $in operator - business or history books");
printjson(lab.catalog_book.find({ category: { $in: ["business", "history"] } }, { title: 1, category: 1, _id: 0 }).toArray());

print("\n5) Array query - books with the keyword 'nosql'");
printjson(lab.catalog_book.find({ keywords: "nosql" }, { title: 1, keywords: 1, _id: 0 }).toArray());

print("\n6) Embedded-document query (dot notation) - loans by borrower e-mail");
printjson(lab.catalog_loan.find({ "borrower.email": "student1@example.com" },
  { "borrower.full_name": 1, status: 1, due_at: 1, _id: 0 }).toArray());

print("\n7) Logical operators - computing books published after 2021 OR with 'python' keyword");
printjson(lab.catalog_book.find({
  $or: [
    { category: "computing", publication_year: { $gt: 2021 } },
    { keywords: "python" }
  ]
}, { title: 1, _id: 0 }).toArray());

print("\n8) Count, sort and limit");
print("Issued loans:", lab.catalog_loan.countDocuments({ status: "issued" }));
printjson(lab.catalog_book.find({}, { title: 1, _id: 0 }).sort({ title: 1 }).limit(3).toArray());

print("\n9) Overdue loans - issued AND due before a given date");
printjson(lab.catalog_loan.find({ status: "issued", due_at: { $lt: ISODate("2026-12-31T00:00:00Z") } },
  { "borrower.full_name": 1, due_at: 1, _id: 0 }).toArray());

print("\n10) Aggregation - copies on loan per book (referencing + $lookup)");
printjson(lab.catalog_loan.aggregate([
  { $match: { status: "issued" } },
  { $group: { _id: "$book_id", on_loan: { $sum: 1 } } },
  { $lookup: { from: "catalog_book", localField: "_id", foreignField: "_id", as: "book" } },
  { $unwind: "$book" },
  { $project: { _id: 0, title: "$book.title", total_copies: "$book.total_copies", on_loan: 1,
                available: { $subtract: ["$book.total_copies", "$on_loan"] } } }
]).toArray());
