// ---------------------------------------------------------------------------
// Task 2 - CREATE.   Run with:  mongosh --file docs/mongo/01_create_and_insert.js
// Uses a separate lab database (library_lab) so the Django data stays clean.
// Collection names mirror what Django creates: <app>_<model> -> catalog_book.
// ---------------------------------------------------------------------------
const lab = db.getSiblingDB("library_lab");
lab.dropDatabase();                       // start from a clean slate

// Collections are created implicitly on first insert; explicit creation shown here.
lab.createCollection("catalog_book");
lab.createCollection("catalog_member");
lab.createCollection("catalog_loan");

// Fixed ObjectIds so documents can reference each other (data modelling by reference).
const bookPython = ObjectId("66b000000000000000000101");
const bookDb     = ObjectId("66b000000000000000000102");
const bookMongo  = ObjectId("66b000000000000000000103");
const memberOne  = ObjectId("66b000000000000000000201");
const memberTwo  = ObjectId("66b000000000000000000202");

// --- insertOne --------------------------------------------------------------
printjson(lab.catalog_book.insertOne({
  _id: bookPython,
  title: "Python Programming",
  author: "John Smith",
  isbn: "9780000000001",                         // String (unique)
  category: "technology",
  publication_year: 2023,                        // Int32
  total_copies: 5,                               // Int32
  keywords: ["python", "programming"],           // Array of strings
  description: "Introduction to Python programming.",
  created_at: new Date()                         // Date
}));

// --- insertMany -------------------------------------------------------------
printjson(lab.catalog_book.insertMany([
  {
    _id: bookDb, title: "Database Systems", author: "Mary Jones", isbn: "9780000000002",
    category: "computing", publication_year: 2022, total_copies: 3,
    keywords: ["database", "design"], description: "Database design and implementation.",
    created_at: new Date()
  },
  {
    _id: bookMongo, title: "Learning MongoDB", author: "Sara Khalid", isbn: "9780000000005",
    category: "computing", publication_year: 2024, total_copies: 3,
    keywords: ["mongodb", "nosql"], description: "Document modelling, indexing and aggregation.",
    created_at: new Date()
  },
  {
    title: "A Short History of Bahrain", author: "Layla Hasan", isbn: "9780000000007",
    category: "history", publication_year: 2019, total_copies: 2,
    keywords: ["bahrain", "history"], description: "From Dilmun to the modern kingdom.",
    created_at: new Date()
  },
  {
    title: "The Lean Startup Basics", author: "Eric Rowe", isbn: "9780000000008",
    category: "business", publication_year: 2018, total_copies: 3,
    keywords: ["startup", "management"], description: "Building and testing business ideas.",
    created_at: new Date()
  }
]));

printjson(lab.catalog_member.insertMany([
  { _id: memberOne, full_name: "Demo Student One", email: "student1@example.com",
    phone: "+97336000001", joined_at: new Date() },
  { _id: memberTwo, full_name: "Ali Ali", email: "ali.ali@example.com",
    phone: "+97336000003", joined_at: new Date() }
]));

// Loans: 'borrower' is an EMBEDDED document, 'book_id' / 'member_id' are REFERENCES.
printjson(lab.catalog_loan.insertMany([
  {
    book_id: bookDb, member_id: memberOne,
    borrower: { full_name: "Demo Student One", email: "student1@example.com" },
    status: "returned", issued_at: new Date("2026-12-04T09:00:00Z"),
    due_at: new Date("2026-12-18T09:00:00Z"), returned_at: new Date("2026-12-07T10:30:00Z")
  },
  {
    book_id: bookPython, member_id: memberOne,
    borrower: { full_name: "Demo Student One", email: "student1@example.com" },
    status: "returned", issued_at: new Date("2026-12-05T11:00:00Z"),
    due_at: new Date("2026-12-19T11:00:00Z"), returned_at: new Date("2026-12-08T12:00:00Z")
  },
  {
    book_id: bookMongo, member_id: memberTwo,
    borrower: { full_name: "Ali Ali", email: "ali.ali@example.com" },
    status: "issued", issued_at: new Date("2026-12-08T08:00:00Z"),
    due_at: new Date("2026-12-22T08:00:00Z"), returned_at: null
  }
]));

print("Books:", lab.catalog_book.countDocuments(),
      " Members:", lab.catalog_member.countDocuments(),
      " Loans:", lab.catalog_loan.countDocuments());
