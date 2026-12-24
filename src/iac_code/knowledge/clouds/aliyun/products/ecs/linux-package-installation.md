# Linux 软件包安装与源码编译

在已有 ECS 上安装软件或通过云助手下发脚本前，先核实目标机的发行版、架构、已装版本与启用的软件源。镜像名称和其他机器的安装记录只能作为线索。返回 [ECS 产品指南](knowledge://clouds/aliyun/products/ecs/ecs.md)。

## 软件源与排除策略

- 在使用 DNF 的系统上（如 Alibaba Cloud Linux），用 `dnf repolist --enabled` 查看启用的源。以 LNMP 为例，安装前用 `dnf list --available --showduplicates nginx` 核对 Nginx 候选。确认 PHP、MySQL 等所选版本可用，缺少目标版本时先说明并核实来源，不能直接降级。
- Nginx 等包出现 `filtered out by exclude filtering` 时，检查 `/etc/dnf/dnf.conf` 和 `/etc/yum.repos.d/*.repo` 中的 `exclude`、`excludepkgs` 和 `includepkgs`。区分策略过滤、仓库不可用与确实无候选。不能从单台实例推断整个发行版缺包。
- 让预检结果决定是否安装。查询失败或没有目标候选时保留诊断信息，停止该包的安装，不要用 `|| true` 忽略后再试装。遇到过滤时说明需要确认的策略。获准例外后，仅在必要的事务中针对对应配置段处理，核对实际变更范围。不要改写全局配置或给所有安装命令统一加 `--disableexcludes=all`。[DNF 配置](https://dnf.readthedocs.io/en/latest/conf_ref.html) · [命令选项](https://dnf.readthedocs.io/en/latest/command_ref.html)

## 编译开关与依赖

先确定所选功能需要的开发包和版本。安装后、运行 `configure` 前检查编译环境实际能否找到兼容的头文件和库。包安装成功也可能版本不符。

以 PHP 8.5 的 ZIP 扩展为例，启用 `--with-zip` 前要验证 libzip。可查 `libzip-devel` 候选。将目标源码 `ext/zip/config.m4` 中包含库名和全部版本条件的表达式交给 `pkg-config --exists "$requirements"`。不要只比较最低版本或自行拆分条件，以免漏掉排除的版本。[PHP ZIP 安装说明](https://www.php.net/manual/en/zip.installation.php) · [PHP 8.5 构建条件](https://github.com/php/php-src/blob/PHP-8.5/ext/zip/config.m4)

- 必选依赖不满足时，先补齐并复验，仍不满足就停止并说明缺项。不要只记录告警后继续编译。
- 可选依赖不满足时，去掉对应开关并告知影响，保留其余功能与版本。依赖满足时保留已选扩展。
