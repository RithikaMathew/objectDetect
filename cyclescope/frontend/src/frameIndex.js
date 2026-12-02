// Reuse indexes when metadata edits retain the same trajectory arrays.
const indexes=new WeakMap(),sets=new WeakMap();
export function frameIndex(rows,field=0){
 if(!rows)return new Map();
 let variants=indexes.get(rows);if(!variants){variants=new Map();indexes.set(rows,variants);}
 if(!variants.has(field))variants.set(field,new Map(rows.map(row=>[Number(row[field]),row])));
 return variants.get(field);
}
export function cachedSet(values){if(!values)return new Set();if(!sets.has(values))sets.set(values,new Set(values));return sets.get(values);}
