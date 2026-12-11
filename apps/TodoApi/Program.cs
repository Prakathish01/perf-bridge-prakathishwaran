using System.Threading.RateLimiting;
using Microsoft.AspNetCore.RateLimiting;
using Microsoft.EntityFrameworkCore;

var baseWebRoot = Path.Combine(AppContext.BaseDirectory, "wwwroot");
var builder = WebApplication.CreateBuilder(new WebApplicationOptions
{
    Args = args,
    WebRootPath = Directory.Exists(baseWebRoot) ? baseWebRoot : "wwwroot"
});

// Add services to the container.
builder.Services.AddDbContext<TodoDb>(opt => opt.UseInMemoryDatabase("TodoList"));
builder.Services.AddRateLimiter(options =>
{
    options.RejectionStatusCode = StatusCodes.Status429TooManyRequests;
    options.AddFixedWindowLimiter("fixed", opt =>
    {
        opt.PermitLimit = 10;
        opt.Window = TimeSpan.FromSeconds(10);
        opt.QueueProcessingOrder = QueueProcessingOrder.OldestFirst;
        opt.QueueLimit = 0;
    });
});


// Swagger / OpenAPI documentation
builder.Services.AddEndpointsApiExplorer();
builder.Services.AddSwaggerGen();

var app = builder.Build();

// Configure the HTTP request pipeline.
app.UseSwagger();
app.UseSwaggerUI();

app.UseHttpsRedirection();
app.UseDefaultFiles();
app.UseStaticFiles();
app.UseRateLimiter();

// --- Todo CRUD Endpoints ---
var todoItems = app.MapGroup("/todoitems");

todoItems.MapGet("/", async (TodoDb db) =>
    await db.Todos.ToListAsync());

todoItems.MapGet("/complete", async (TodoDb db) =>
    await db.Todos.Where(t => t.IsComplete).ToListAsync());

todoItems.MapGet("/{id:int}", async (int id, TodoDb db) =>
    await db.Todos.FindAsync(id)
        is Todo todo
            ? Results.Ok(todo)
            : Results.NotFound());

todoItems.MapPost("/", async (Todo todo, TodoDb db) =>
{
    db.Todos.Add(todo);
    await db.SaveChangesAsync();
    return Results.Created($"/todoitems/{todo.Id}", todo);
});

todoItems.MapPut("/{id:int}", async (int id, Todo inputTodo, TodoDb db) =>
{
    var todo = await db.Todos.FindAsync(id);
    if (todo is null) return Results.NotFound();

    todo.Name = inputTodo.Name;
    todo.IsComplete = inputTodo.IsComplete;

    await db.SaveChangesAsync();
    return Results.NoContent();
});

todoItems.MapDelete("/{id:int}", async (int id, TodoDb db) =>
{
    if (await db.Todos.FindAsync(id) is Todo todo)
    {
        db.Todos.Remove(todo);
        await db.SaveChangesAsync();
        return Results.NoContent();
    }
    return Results.NotFound();
});

// --- D1.5 Lab Endpoints ---
var lab = app.MapGroup("/lab");

// 1. /lab/delay/{ms} - delays response asynchronously
lab.MapGet("/delay/{ms:int}", async (int ms) =>
{
    await Task.Delay(ms);
    return Results.Ok(new { message = $"Delayed by {ms} ms", delayMs = ms });
});

// 2. /lab/status/{code} - returns the exact HTTP status code requested
lab.MapGet("/status/{code:int}", (int code) =>
    Results.StatusCode(code));

// 3. /lab/payload/{kb} - returns a text payload of approximately {kb} kilobytes
lab.MapGet("/payload/{kb:int}", (int kb) =>
{
    int bytesCount = Math.Max(1, kb * 1024);
    var payload = new string('X', bytesCount);
    return Results.Text(payload, "text/plain");
});

// 4. /lab/echo - echoes back whatever body was submitted
lab.MapPost("/echo", async (HttpRequest request) =>
{
    using var reader = new StreamReader(request.Body);
    var body = await reader.ReadToEndAsync();
    return Results.Text(body, request.ContentType ?? "text/plain");
});

// 5. /lab/ratelimit - D4.6 ASP.NET Core fixed-window limiter (10 requests / 10s -> 429)
lab.MapGet("/ratelimit", () =>
    Results.Ok(new { status = "allowed", timestamp = DateTimeOffset.UtcNow }))
    .RequireRateLimiting("fixed");

app.Run();

// --- Models ---
public class Todo
{
    public int Id { get; set; }
    public string? Name { get; set; }
    public bool IsComplete { get; set; }
}

public class TodoDb : DbContext
{
    public TodoDb(DbContextOptions<TodoDb> options)
        : base(options) { }

    public DbSet<Todo> Todos => Set<Todo>();
}
