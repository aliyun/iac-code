# PolarDB-X 实例级账号创建与变更可行性

在已有 PolarDB-X 1.0（DRDS）实例上，用 `ALIYUN::DRDS::Account` 创建账号并授予库权限。仅需账号名时直接传入既有账号名。接管外部账号前先核对[既有账号配置迁移与旧账号保护](knowledge://clouds/aliyun/products/polardbx/account-existing-migration.md)。

建库配置见[变更可行性排查](knowledge://clouds/aliyun/products/polardbx/database-update-decisions.md)，查询刷新见[刷新策略与输出复核](knowledge://clouds/aliyun/products/polardbx/datasource-refresh-decisions.md)，实例升级见[产品形态分层判断](knowledge://clouds/aliyun/products/polardbx/product-form-decisions.md)。

## 用途、依赖与对象标识

- 本类型用于创建**实例级账号**，不创建实例、数据库、网络或底层存储。必填 `InstanceId`、`DrdsAccountName`、`Password`、`DbPrivileges`，类型、子项结构与返回清单见下文；另有可选 `Description`（String，账号描述）。
- `InstanceId` 指向已存在的 PolarDB-X/DRDS 实例，不是底层 RDS 实例 ID，也不是库名。
- `DbPrivileges` 的 schema 长度约束为 1–1000，即创建时至少声明 1 项、最多 1000 项库权限；每项必填子属性 `DbName`（String，数据库名称）与 `Privilege`（String，账户权限）。官方取值说明列出 `R`（读取权限）、`W`（写入权限）、`DDL`（执行数据定义语言操作）、`DML`（执行数据操作语言操作）；这是取值说明而非完整枚举校验，完整定义查[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-drds-account)。
- 授权目标库由既有库或 `ALIYUN::DRDS::DrdsDB` 提供：本资源只声明权限，不建库，子项 `DbName` 与建库资源的 `DbName` 同名但分属不同资源。同栈先建库再授权时，引用同一库名参数不产生执行依赖（建库资源无返回属性可引用），需显式 `DependsOn` 建库资源或等效引用，规则见[创建与查询操作决策](knowledge://clouds/aliyun/products/polardbx/database-operations.md)。官方摘录未说明 `DbName` 指向的库不存在、或声明同名既有账号时的行为，需查官方定义或目标环境。
- 与垂直拆分的账号前提区分：`DrdsDB` 的 `AccountName` 仅在垂直拆分场景引用既有账号名，要求该账号对所有相关 RDS 数据库具备访问权限，授权在 RDS 侧预先完成（见[拆分方式选型](knowledge://clouds/aliyun/products/polardbx/database-sharding.md)）；建库资源不创建账号，也不做授权。账号自身的创建与变更走本资源。

## 允许更新的属性

| 变更诉求 | 涉及属性（层级） | 官方允许更新 | 判定 |
| --- | --- | --- | --- |
| 轮换账号密码 | `Password`（顶层） | 是 | 可经栈更新原地完成，不必重建账号 |
| 修改账号描述 | `Description`（顶层，可选） | 是 | 可经栈更新原地完成 |
| 更换账号名 | `DrdsAccountName`（顶层） | 否 | 不是原地属性更新路径 |
| 更换目标实例 | `InstanceId`（顶层） | 否 | 不是原地属性更新路径 |
| 增删授权库、更换授权库名 | `DbPrivileges`（列表整体）、子项 `DbName` | 否 | 两项均为“否”，不是原地属性更新路径 |
| 改既有授权项的权限取值 | `DbPrivileges` 子项 `Privilege` | 是（子项） | 子项为“是”，但承载它的列表为“否”，按下节边界处理 |

表中“是/否”逐项取自官方属性表与 `DbPrivileges` 子属性表的“允许更新”列。不在表内的诉求先查[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-drds-account)或目标环境实时 `GetResourceType`，不用“属性存在”或“schema 可选”推断可更新性。

## 列表整体与子项标注不一致的边界

- 只改既有某库项的 `Privilege`（`DbName` 集合不变）：子项允许更新为“是”，而官方未说明列表整体“否”与子项“是”在栈更新时的优先关系、生效范围与失败表现。提交前用目标环境实时 `GetResourceType` 与官方资源定义核对这一差异并保留两项原文标注；实际结果以栈更新事件与资源状态为准，不预写报错、替换或重建行为。
- 换账号名或换实例意味着账号身份或所属实例变化：先核对下游引用（例如引用该账号名的建库资源 `AccountName`、模板输出与跨栈引用），再决定替代路径；官方未给出替换或重建行为，不臆测。
- 命中“否”的替代方向（另行新建账号资源、在账号管理侧调整等）其可行性、步骤、影响与停机要求不在 ROS 资源正文中，按官方账号管理资料或目标环境核实，本页不推断。

## 与建库资源账号字段的区分

- [`ALIYUN::DRDS::DrdsDB`](https://help.aliyun.com/zh/ros/developer-reference/aliyun-drds-drdsdb#concept-1995583) 的 `AccountName`、`Password`（及全部 10 个属性）允许更新均为“否”，且创建资源无 `Fn::GetAtt` 返回，见[变更可行性排查](knowledge://clouds/aliyun/products/polardbx/database-update-decisions.md)。那是建库时随库传入的账号字段，不是实例级账号资源。
- 实例账号密码可更新，建库时传入的密码不可更新。两者都不提供密码回读。

## 返回属性与输出

- 官方 `Fn::GetAtt` 返回属性：`DbPrivileges` 数据库权限信息、`Description` 账号描述、`DrdsAccountName` 账号名称、`Host` 数据库的访问地址、`AccountType` 账号类型。
- 输出账号名、访问地址或账号类型经 `Fn::GetAtt` 读本资源返回属性，不用 `Ref` 资源自身、不回显输入参数；调用方明确指定 `Ref` 或其他引用目标时按其约定逐项核对。
- 本资源自带返回属性，读账号名、访问地址或账号类型不必追加查询；建库资源 `DrdsDB` 官方返回值为无，库属性要靠 `DATASOURCE::DRDS::DrdsDB` 查询，两者返回清单不可互套。
- 官方 `Fn::GetAtt` 清单未列出 `Password`、`InstanceId`，不能把读回密码当作核对路径；更新后可读回 `DbPrivileges`、`Description` 复核，生效以栈更新事件与资源状态为准。
- `Host` 是数据库访问地址，不是账号名或实例 ID，三者不能互相替代。`AccountType` 官方只写“账号类型”，摘录未给出取值集合；`Description` 的默认备注说明摘录标注不完整：两者都不据摘录推断，完整语义与类型查[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-drds-account)。
- `AccountType`、`Host` 只出现在返回值：官方属性表的可写属性只有 `InstanceId`、`DrdsAccountName`、`Password`、`DbPrivileges`、`Description`，没有账号类型输入。要求特定账号类型时本资源属性层无从选择，需查官方账号管理资料，不据 `Description` 的默认备注反推类型规则。

## 绑定与字段类型

- 实例属性是 `InstanceId`，不是建库资源的 `DrdsInstanceId`；账号名是 `DrdsAccountName`，不是建库的 `AccountName`；`DrdsDatabaseName`、`RefreshOptions` 是数据源输入，本资源没有。逐属性核对 `Ref`，不借用另一资源的输入。
- 类型取所绑属性的官方类型：`DbPrivileges` 为 List；`Password`、`DrdsAccountName`、`InstanceId` 为 String。列表内容仍按官方 `DbPrivileges` 结构逐项核对。
- 本资源必填范围以本页为准，不套用两个 DrdsDB 资源的“唯一必填字段”结论；DrdsDB 与数据源的字段类型与必填范围见[能力与 Schema 边界](knowledge://clouds/aliyun/products/polardbx/capabilities.md)。
- 密码等敏感值经模板参数传入，不在模板、输出或文档中硬编码明文。

## 提交栈更新前的排查步骤

1. **诉求映射到属性**：把变更诉求逐项映射到上表属性并查“允许更新”列；字段含义不明时读[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-drds-account)，不按参数名猜。
2. **命中“否”先定替代路径**：账号名、实例、授权库列表与子项 `DbName` 命中“否”时，先定替代方向并核对前提再改模板，避免提交无效栈更新。
3. **命中“是”走常规更新**：`Password`、`Description` 可走常规模板更新，逐项回读属性绑定与引用；仅改权限取值的情形先按上节边界核对后再提交。此时 `InstanceId`、`DrdsAccountName`、`DbPrivileges` 仍必填，模板中保持原值；混入“否”项的更新不因含“是”项整体放行。

## 资料核对

- 用 API/SDK 参数推断 ROS 属性；官方元数据或文档临时不可用时按[官方资料核对与未决边界](knowledge://clouds/aliyun/products/polardbx/lookup-order-and-retry.md)处理，不把临时失败当资源不受支持。

资料：[`ALIYUN::DRDS::Account` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-drds-account) · [ROS 模板参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10) · [账号故障分流](knowledge://clouds/aliyun/products/polardbx/account-troubleshooting.md)。
