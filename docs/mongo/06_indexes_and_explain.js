// ---------------------------------------------------------------------------
// Task 2 - INDEXES and QUERY DIAGNOSIS with explain("executionStats").
//   mongosh --file docs/mongo/06_indexes_and_explain.js    (after 05_bulk_seed.js)
//
// Two representative queries taken from the application:
//   Q1  catalogue page : books of one category, alphabetical by title
//   Q2  member profile : issued loans of one member
// Each is explained BEFORE and AFTER creating a supporting index.
// ---------------------------------------------------------------------------
const lab = db.getSiblingDB("library_lab");

// Collapse the (long) explain output into the numbers the report discusses.
function summarise(label, exp) {
  const s = exp.executionStats;
  // walk down the winning plan to list stage names, e.g. FETCH > IXSCAN
  const stages = [];
  let node = exp.queryPlanner.winningPlan;
  while (node) { stages.push(node.stage); node = node.inputStage || (node.inputStages && node.inputStages[0]); }
  print("\n--- " + label + " ---");
  printjson({
    winningPlan: stages.join(" > "),
    indexName: (function f(n) { return n ? (n.indexName || f(n.inputStage)) : undefined; })(exp.queryPlanner.winningPlan),
    nReturned: s.nReturned,
    totalKeysExamined: s.totalKeysExamined,
    totalDocsExamined: s.totalDocsExamined,
    executionTimeMillis: s.executionTimeMillis
  });
}

// Make sure only the default _id index exists before measuring.
lab.catalog_book.dropIndexes();
lab.catalog_loan.dropIndexes();

const someMember = lab.catalog_loan.findOne().member_id;

// ===== Query 1 =============================================================
const q1 = () => lab.catalog_book.find({ category: "computing" }).sort({ title: 1 });

print("=========== QUERY 1: catalog_book.find({category:'computing'}).sort({title:1})");
printjson(q1().explain("executionStats"));           // full output for the screenshot
summarise("Q1 BEFORE index (expect COLLSCAN + in-memory SORT)", q1().explain("executionStats"));

// Compound index: Equality -> Sort (the ESR rule), so the index also delivers the order.
print("\nCreating index:", lab.catalog_book.createIndex(
  { category: 1, title: 1 }, { name: "book_category_title_idx" }));

printjson(q1().explain("executionStats"));
summarise("Q1 AFTER index (expect IXSCAN, no SORT stage)", q1().explain("executionStats"));

// ===== Query 2 =============================================================
const q2 = () => lab.catalog_loan.find({ member_id: someMember, status: "issued" });

print("\n=========== QUERY 2: catalog_loan.find({member_id: <id>, status:'issued'})");
printjson(q2().explain("executionStats"));
summarise("Q2 BEFORE index (expect COLLSCAN over 100,000 docs)", q2().explain("executionStats"));

print("\nCreating index:", lab.catalog_loan.createIndex(
  { member_id: 1, status: 1 }, { name: "loan_member_status_idx" }));

printjson(q2().explain("executionStats"));
summarise("Q2 AFTER index (expect IXSCAN + FETCH, docsExamined == nReturned)", q2().explain("executionStats"));

print("\nIndexes now present:");
printjson(lab.catalog_book.getIndexes());
printjson(lab.catalog_loan.getIndexes());
