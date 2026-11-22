import { sqliteTable, text, integer } from 'drizzle-orm/sqlite-core';
export const records = sqliteTable('career_records', {id:text('id').primaryKey(), payload:text('payload').notNull(), revision:integer('revision').notNull().default(0)});
