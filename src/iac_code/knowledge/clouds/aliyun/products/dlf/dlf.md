# 数据湖构建 DLF（Data Lake Formation）

数据湖构建 DLF（Data Lake Formation）是阿里云提供的全托管统一元数据与数据存储及管理平台，用于元数据管理、权限管理和存储优化，并与多个阿里云大数据计算引擎对接，可支撑云原生数据湖及 OpenLake 方案的构建与管理。产品能力说明见[官方产品文档](https://help.aliyun.com/zh/dlf/)。

本入口聚焦 ROS 中已核实的数据湖元数据目录（Catalog）资源：`ALIYUN::DLF::Catalog` 与 `ALIYUN::DataLakeFormation::Catalog`。其他 DLF 资源未在本知识库核实，使用前先查询官方资源目录或 `GetResourceType`。

## 核心选型

- **按名称同栈创建目录**：没有现成目录 ID，且当前栈负责目录创建生命周期时，采用 `ALIYUN::DataLakeFormation::Catalog`。该类型以必填 `Name` 指定目录名称，创建后可通过 `Fn::GetAtt` 读取 `CatalogId` 等输出，再交给同栈下游资源或模板输出。官方定义见[ALIYUN::DataLakeFormation::Catalog](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datalakeformation-catalog)。
- **按已确定的 Catalog ID 创建目录**：需求明确采用该类型或调用方已给出目录标识时，使用 `ALIYUN::DLF::Catalog`。`CatalogId` 为必填输入，可按业务需要配置 `Description`、`LocationUri`、`Owner`。官方定义见[ALIYUN::DLF::Catalog](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dlf-catalog#concept-79a919d)。
- **复用已有目录与同栈创建分别判断**：仅使用已有目录时，优先把现有目录 ID 作为输入传给真正使用目录的配置或下游资源；本知识库未核实 ROS Catalog 资源支持导入或复用已有目录，不要把 `CatalogId` 当作导入开关。只有当前栈确实负责创建并管理目录生命周期时，才声明 Catalog 资源。
- **类型名逐字保留**：两个类型均为官方 ROS 资源，但 schema、必填字段、输出和更新能力各自独立，不是别名或自动迁移对象。需求已指定类型名时不得因字段相似而替换；未指定时按目录创建方式与当前官方 schema 选择。
- **不虚构前置依赖**：已核实官方 schema 未列出 Catalog 必须前置声明的 OSS、RAM、计算或其他 DLF 资源。`LocationUri` 指向 OSS 不等于必须同栈创建 OSS；存储、权限和引擎连通按业务另行配置与验证。ROS `Condition` 只控制资源或输出是否生效，不改变 Catalog 的必填字段、模式或输出列表。

字段模式、输入/输出边界、更新能力与可选字段取舍见[目录资源选型与字段边界](knowledge://clouds/aliyun/products/dlf/catalog-selection.md)。

服务开通、RAM 授权、目录配额、命名唯一性、Paimon/Hive 选择、存储冗余和删除前置条件见[目录生命周期与运行边界](knowledge://clouds/aliyun/products/dlf/catalog-lifecycle.md)。

## 适用边界

本入口用于 ROS 模板设计与配置判断。`Type`、`Options` 内部结构、资源 `Ref` 返回值等未在已核实摘要中给出的信息，应查询对应官方资源定义，不从相邻类型、控制台选项或 API/SDK 参数名推断。模板 schema 校验通过只说明声明符合资源定义，不表示库存、权限、部署或运行时状态已验证。
