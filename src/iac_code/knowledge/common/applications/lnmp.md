# LNMP 部署与 PHP-FPM 选型

## 选择安装方式

- 部署 LNMP 前核对 Linux 发行版、架构、内存、已有服务和软件源策略。区分 Nginx、PHP、MySQL 的版本要求，列出应用需要的 PHP 扩展。已有站点先确认数据目录、配置和备份，避免重新初始化数据库或覆盖站点。
- PHP 指定了版本时，优先核对可维护的预编译包。默认源缺少目标版本或没有 DNF 模块流，仍可查独立版本包和可用的容器镜像。不要静默降级或擅自引入第三方软件源。
- 先查候选包，再模拟安装包含 CLI、FPM 和所需扩展的完整组合。以 DNF 为例，用 `dnf repolist --enabled` 查看已启用的源，用 `dnf list --available --showduplicates 'php*'` 核对包名和版本，再用 `dnf install --assumeno <包列表>` 检查缺失依赖和替换系统库的风险。模拟安装主动取消时要看事务摘要，不能只看退出码。

## 独立版本包与兼容性

- [Remi 的 remi-safe 仓库](https://blog.remirepo.net/pages/English-FAQ)提供可并行安装的 PHP Software Collections，无需启用 DNF 模块流。例如 PHP 8.4 和 8.5 可分别查询 `php84-php-fpm`、`php85-php-fpm`，CLI、MySQL 驱动和 Redis 扩展也要匹配版本前缀。确认来源、签名、维护周期和更新路径后再采用。
- [Alibaba Cloud Linux 4](https://help.aliyun.com/zh/alinux/product-overview/features-and-advantages/) 独立演进，不能按系统版本号推断 EL 包兼容性。在 4.0.8 x86_64 镜像上，Remi EL8 的 PHP-FPM 曾配合系统的 `openssl1.1` 和 `alinux4-devel` 中的 `scl-utils` 运行成功，同期 EL9 包依赖该镜像缺少的 `OPENSSL_3.2.0`。其他镜像和扩展需单独核实。不要强换系统 OpenSSL 或跳过依赖检查。
- 若软件包不满足要求，评估受信任的 PHP-FPM 镜像，确认扩展、站点挂载路径和网络可达性。确需源码编译时，尤其是小内存主机，优先在兼容的独立构建环境产出制品。构建中断且无法确认中间产物完整时，保留日志，换干净目录重建。

## 连接与验收

- 同机部署时，为数据库缓存、FPM 工作进程和其他服务共同预留内存。按单个 PHP 工作进程的实测内存估算 `pm.max_children` 上限，压测时同时观察数据库连接数和内存余量。
- 核对应用使用的数据库地址、端口或套接字。容器内的 `localhost` 指向当前容器，跨容器访问应使用双方可达的服务地址。已有 MySQL 数据目录先确认版本兼容和迁移方案。
- 对照 [PHP-FPM 池配置](https://www.php.net/manual/en/install.fpm.configuration.php) 的 `listen` 设置 [Nginx](https://www.php.net/manual/en/install.unix.nginx.php) 的 `fastcgi_pass`。使用 Unix Socket 时核对 Nginx 工作进程的用户、目录访问权限和套接字读写权限。若设置了 `listen.acl_users`，在 ACL 中授权实际用户，单改 `listen.owner` 或 `listen.group` 不生效。
- 检查所选版本的 FPM 服务及 Nginx 配置，通过站点实际请求验证 PHP 版本、必需扩展、MySQL 连接及按需配置的 Redis 访问。仅看 `php -v` 无法确认站点使用了哪个 FPM。临时探针只在本机开放，验证后移除。
