# BEpusdt 部署与数据持久化

BEpusdt v1.24.4 只支持 SQLite 或 PostgreSQL，不支持 MySQL。与 New-API 同机共存时，New API 可通过 `SQL_DSN` 连接自己的 MySQL。两个应用分别配置存储，不能按同机数据库推断驱动支持，也不要用不同库名让两者共用 MySQL。

- 单实例默认使用 SQLite，`SQLITE` 指定文件路径（默认 `/var/lib/bepusdt/sqlite.db`）。容器要将数据库所在目录映射到持久卷，保留 WAL 等旁文件。在线备份可用 SQLite 的 `.backup`，避免仅复制运行中的主文件。
- 使用 PostgreSQL 时，为 BEpusdt 配置独立数据库和受限账号，通过密文注入 `POSTGRESQL_DSN`。设置后使用 PostgreSQL，备份该库（如 `pg_dump`），不要备份空置的 SQLite 文件。

资源清单和拓扑都应明确每个应用实际读写的存储。SQLite 对应本地文件卷，无须数据库端口。升级或更换镜像时核对目标版本的启动参数和驱动。

参考 [v1.24.4 启动参数](https://github.com/v03413/BEpusdt/blob/v1.24.4/app/cmd/flag.go)和[数据库初始化](https://github.com/v03413/BEpusdt/blob/v1.24.4/app/model/model.go#L27-L34)。
