<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

return new class extends Migration
{
    /**
     * Run the migrations.
     */
    public function up(): void
    {
        Schema::create('invoices', function (Blueprint $table) {
            $table->bigIncrements('id_invoice');
            $table->foreignId('id_user')->constrained('users', 'id_user');
            $table->string('supplier_name');
            $table->string('numero_invoice');
            $table->string('ICE');
            $table->string('amount');
            $table->string('designation');
            $table->string('file_name');
            $table->string('currency');
            $table->string('status');
            $table->string('date_invoice');
            $table->timestamps();
        });
    }

    /**
     * Reverse the migrations.
     */
    public function down(): void
    {
        Schema::dropIfExists('invoice');
    }
};
