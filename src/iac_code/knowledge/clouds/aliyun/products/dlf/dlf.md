# 数据湖构建 DLF（Data Lake Formation）

数据湖构建 DLF 是全托管的统一元数据和数据存储及管理平台，提供元数据管理、权限管理和存储优化等能力，与多个阿里云大数据计算引擎无缝对接，实现元数据、湖表格式与数据存储的统一，支撑云原生数据湖与 OpenLake 解决方案的构建和管理（[产品简介](https://help.aliyun.com/zh/dlf/)）。在 ROS 原生模板中，通过 Catalog 资源以声明式方式创建并维护数据湖数据目录（Catalog）的元数据。本页覆盖官方资源目录收录的两个 Catalog 类型；其他 DLF 资源未在本页核实，需要时查询官方 ROS 资源目录。

## 核心选型：两个 Catalog 类型

两个类型名各有独立官方文档与属性 schema，不是可互换的别名；官方资料未给出二者互为别名、替代或迁移的关系。类型名按用户或任务指定逐字书写，属性集不可混用；未指定时先经官方资源目录或 ROS `GetResourceType` 确认支持的类型名再选择。

| 资源类型 | 用途 | 必填输入 | 可选输入 | Fn::GetAtt 输出 |
| --- | --- | --- | --- | --- |
| `ALIYUN::DLF::Catalog` | 按已知目录 ID 声明并维护目录 | `CatalogId` | `Description`、`LocationUri`、`Owner` | `CatalogId` |
| `ALIYUN::DataLakeFormation::Catalog` | 按名称创建目录 | `Name` | `IsShared`、`Options`、`ShareId`、`Type` | `CatalogId`、`IsShared`、`Name`、`Options`、`ShareId`、`Type` |

- 新建目录、由服务生成标识：选 `ALIYUN::DataLakeFormation::Catalog`（[官方 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datalakeformation-catalog)），必填 `Name`；`CatalogId` 对该类型仅是输出属性，不得写入 `Properties`。
- 声明或维护一个已知 ID 的目录：选 `ALIYUN::DLF::Catalog`（[官方 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dlf-catalog)），必填 `CatalogId`（数据库分类命名空间，官方描述默认使用阿里云账号 ID；可直接给定、由参数注入或引用创建资源的输出），并维护可选的 `Description`、`LocationUri`、`Owner`。
- 字段取值模式、输出核对、`Ref` / `Fn::GetAtt` 合法目标、条件创建与先创建后维护的依赖写法见专题[创建与维护数据目录](knowledge://clouds/aliyun/products/dlf/catalog-create-maintain.md)。

## 关键约束与操作判断

- 目录变更结论：`ALIYUN::DLF::Catalog` 只有 `Description`、`LocationUri`、`Owner` 可原地更新，变更涉及必填且不允许更新的 `CatalogId` 时按新建目录并调整下游引用处理；分流决策与离线核对步骤见专题[数据目录变更与配置排查](knowledge://clouds/aliyun/products/dlf/catalog-update-troubleshooting.md)。
- 资源依赖：官方摘要未列出任一 Catalog 类型必须声明的前置资源，不得虚构依赖；跨资源依赖通过 `Ref` / `Fn::GetAtt` 表达，可形成「先创建、后维护」的写法（见创建与维护专题），被引用目标必须已在模板中声明。
- 官方摘要未说明两类资源 `Ref` 的返回值；需要用 `Ref` 取资源返回值时，先查询目标官方 schema 或资源文档。
- 条件创建（`Conditions` 加资源/输出上的 `Condition`）是 ROS 通用机制，不是 DLF 特有约束，不得把个别场景的选择推广为产品全局限制；结构见创建与维护专题。
- `ALIYUN::DataLakeFormation::Catalog` 各属性的允许更新性在离线摘录中未给出，变更其属性前先查其[官方 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datalakeformation-catalog) 的「允许更新」列，不得类推 DLF 版结论。
- 本页与专题仅覆盖模板声明与字段约束的离线核对，不验证存储地址存在性、访问权限、部署或运行时健康。

## 专题导航与读取顺序

先在本页确定类型与必填属性，再按问题所处阶段展开对应专题；字段与决策细节只在专题维护，本页不重复。

- 声明期问题（属性校验失败、输出取不到、需要条件创建或跨资源依赖）：读[创建与维护数据目录](knowledge://clouds/aliyun/products/dlf/catalog-create-maintain.md)。
- 更新期问题（改目录属性、判断能否原地更新、`CatalogId` 误填或更换命名空间）：读[数据目录变更与配置排查](knowledge://clouds/aliyun/products/dlf/catalog-update-troubleshooting.md)。
- 只按调用方参数或已知标识声明 `CatalogId`、并用 `Fn::GetAtt` 回读 `CatalogId` 时，本页选型表与关键约束已足够，不必展开专题；需要核对字面值是否满足目标类型自身模式、或要写入可选属性时再读创建专题。
