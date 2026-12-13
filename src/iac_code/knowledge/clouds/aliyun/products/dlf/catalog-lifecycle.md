# DLF 目录生命周期与运行边界

## 何时采用

本页适用于规划 DLF Catalog 的开通、授权、配额、命名、目录类型、存储冗余和删除。若只判断 ROS 类型、字段或输出，先看[目录资源选型与字段边界](knowledge://clouds/aliyun/products/dlf/catalog-selection.md)。

[Catalog 管理文档](https://help.aliyun.com/zh/dlf/dlf-2-0/user-guide/manage-catalogs)将数据目录（Catalog）定义为 DLF 元数据的顶层逻辑实体，用于按业务或用户隔离元数据，并支撑权限管控、湖数据存储和湖表运维。

## 开通与权限

首次使用 DLF 前需完成阿里云账号角色授权并开通服务；该操作只需首次完成。模板中的 Catalog 声明不能替代这些账号与服务准备。

- RAM 用户执行管控 API 时，需具备 `AliyunDLFFullAccess`，或被授予 Catalog 相关的具体鉴权 Action。
- 数据层面创建 Catalog 通常要求主账号，或用户被赋予 `super_administrator` / `admin` 角色。
- 权限不足应在部署或运行时按实际错误排查，不要把 schema 校验通过当作权限已满足。

## 配额与命名

- 每个账号在每个地域最多可创建 10 个 Catalog；需要更多时官方要求提交工单申请。
- `Catalog名称` 为必选项、唯一标识，不可重名。规划多环境或多业务目录时先确认命名与地域分布，避免依赖重名。
- ROS `ALIYUN::DataLakeFormation::Catalog` 的 `Name` 还有自身 `AllowedPattern`；产品层的“不可重名”与 schema 层的模式是两类约束，需同时满足。

## 目录类型与存储冗余

[快速开始](https://help.aliyun.com/zh/dlf/dlf-2-0/getting-started/data-catalog-quick-start)列出控制台常见的 `Paimon` 与 `Hive` Catalog 类型：新业务推荐 `Paimon`；`Hive` 兼容 HMS，并支持计算引擎使用 Paimon、Iceberg、Delta Lake、Hudi 等湖格式。选择时应以表格式、引擎兼容性和迁移需求为准，而不是默认所有新目录都使用同一种。

[Catalog 管理](https://help.aliyun.com/zh/dlf/dlf-2-0/user-guide/manage-catalogs)中，标准存储可选择本地冗余或同城冗余：本地冗余为默认，数据存于单可用区；同城冗余在同一地域内多可用区冗余，可用性更高但价格也更高。对高可用要求较高的场景官方推荐同城冗余；创建后同城冗余不可变更为本地冗余。

这些控制台选项与 ROS `Type`、`Options` 不是同一层枚举。官方 ROS 摘要未给出二者映射；不能因为产品侧存在 Paimon、Hive 或存储冗余选择，就推断 ROS 字段取值、层级或必填关系。需要写入模板时，先核对目标 ROS 资源 schema。

## 删除

删除 Catalog 前，若 `default` 数据库中存在表，需先删除这些表；若存在 `default` 之外的数据库，需先删除这些数据库及其下的表，否则 Catalog 删除失败。规划目录清理时，应先确认数据库与表的归属，避免只删除 Catalog 资源却留下阻塞删除的元数据。

变更目录时，ROS 更新语义见[目录资源选型与字段边界](knowledge://clouds/aliyun/products/dlf/catalog-selection.md)；产品侧限制不能被模板更新能力覆盖。变更前应同时核对 ROS schema 与产品操作文档。

## 官方依据

- [管理 Catalog](https://help.aliyun.com/zh/dlf/dlf-2-0/user-guide/manage-catalogs)
- [数据目录快速开始](https://help.aliyun.com/zh/dlf/dlf-2-0/getting-started/data-catalog-quick-start)
