# PolarDB-X 既有垂直拆分库迁入模板前的权限与清单核对

本页面向既有 PolarDB-X 1.0（DRDS）垂直拆分库要迁入 ROS 模板并切换访问的场景：提交相关模板前先逐实例逐库核对所引用账号的权限覆盖与清单上限，任一缺失先停手核实，不把账号名存在、部分库已授权或同名新建当作可切换。产品入口见 [PolarDB-X 产品入口](knowledge://clouds/aliyun/products/polardbx/polardbx.md)。约束依据 [`ALIYUN::DRDS::DrdsDB` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-drds-drdsdb#concept-1995583)：垂直拆分 `InstDbName` 最多 5 个 RDS 实例，每项 `DbInstanceId` 的 `ShardDbName` 最多 5 个库；`AccountName` 须拥有所有相应 RDS 数据库访问权限；属性表把全部属性（含 `InstDbName` 子属性）标为“允许更新：否”。官方正文未提供导入或接管既有库的说明，本页核对通过只代表前置条件满足，不代表接管已成立。

即便清单和权限都满足，仍需确认目标环境存在已核实的导入/接管或等效流程；本页只提供迁入前核对，不证明切换可无损完成。

## 何时采用与不适用

- **采用**：既有垂直拆分库要迁入模板并切换访问，迁入前需要证明引用的既有账号覆盖每个底层实例下每个待纳管库，且实例与库清单不超过官方上限。
- **不适用**：新库拆分方式与字段组合见[拆分方式选型](knowledge://clouds/aliyun/products/polardbx/database-sharding.md)；只读基线与返回属性释义见[迁移前只读基线核对](knowledge://clouds/aliyun/products/polardbx/migration-baseline-semantics.md)；已建库配置能否原地更新见[变更可行性排查](knowledge://clouds/aliyun/products/polardbx/database-update-decisions.md)；实例级账号自身的迁入、接管与旧账号保护见[既有账号配置迁移与旧账号保护](knowledge://clouds/aliyun/products/polardbx/account-existing-migration.md)。

## 迁入前逐项核对

1. **固定对象与字段**：记录 `DrdsInstanceId`、`DbName`、`Type=VERTICAL`、`InstDbName` 与 `AccountName`。`DrdsInstanceId` 是 PolarDB-X/DRDS 实例 ID，底层 RDS 实例 ID 只出现在 `InstDbName` 的 `DbInstanceId` 中，两者不能互换。
2. **建立逐实例逐库清单**：按 `InstDbName` 结构列出每个 `DbInstanceId` 与其 `ShardDbName` 的全部库名，形成“实例 → 库”完整清单；两个子字段均必填，缺一项即清单不完整。数量判定：实例不超过 5 个，每个实例的库不超过 5 个；超限先与库的所属方确定拆分或分组方案，不把超限清单硬塞进一个建库资源。只看第一项、只数总库数或只写“若干实例”都不构成核对。
3. **逐实例逐库证明权限覆盖**：对清单中每个“底层 RDS 实例＋库名”组合，逐一取得所引用既有 `AccountName` 具备该库访问权限的证据；账号名存在、账号可登录或仅部分库已授权都不构成覆盖。授权在 RDS 侧预先完成，`ALIYUN::DRDS::DrdsDB` 与 `DATASOURCE::DRDS::DrdsDB` 都不创建账号、不授权、也不校验该前提。
4. **记录非密钥证据**：为每个组合记录账号名、实例 ID、库名、权限来源与核对时间；密码不入模板、输出或本文档。官方 DrdsDB 正文未给出具体权限名，具体权限名按账号与数据库管理资料核对，不在本页推断。
5. **任一缺失先停手**：任一组合无权限、清单无法建立、数量超限或证据缺失时，先停手核实（账号与底层存储的所属方、官方账号与数据库管理资料、目标环境），不提交模板；未决点按[官方资料核对与未决边界](knowledge://clouds/aliyun/products/polardbx/lookup-order-and-retry.md)记录。不以同名新建、修改模板或删除旧库代替逐项核实与接管判定。
6. **回读不可更新边界**：迁入后要调整 `Type`、`InstDbName`（含 `DbInstanceId`、`ShardDbName`）、`AccountName` 等配置时，官方“允许更新”列均为“否”，不能靠改属性原地生效；逐项判定与替代路径见[变更可行性排查](knowledge://clouds/aliyun/products/polardbx/database-update-decisions.md)。
7. **保护既有库与访问路径**：迁入与切换未完成前，不删除、不重建既有库，也不中断原访问路径。`DATASOURCE::DRDS::DrdsDB` 可先按官方释义记录只读基线，但它没有实例 ID 输入，也不证明账号权限、清单上限或无损迁移，基线核对见[迁移前只读基线核对](knowledge://clouds/aliyun/products/polardbx/migration-baseline-semantics.md)。

## 什么不能当接管证据

- 产品兼容说明、标准版原地升级企业版等属产品/实例层能力，不证明既有库可被建库资源接管；层级分界见[产品形态分层判断](knowledge://clouds/aliyun/products/polardbx/product-form-decisions.md)。
- `AccountName` 只引用既有账号名；用 [`ALIYUN::DRDS::Account`](https://help.aliyun.com/zh/ros/developer-reference/aliyun-drds-account) 同名新建不等于既有账号被接管，也不自动补齐逐实例逐库权限，账号接管判定见[既有账号配置迁移与旧账号保护](knowledge://clouds/aliyun/products/polardbx/account-existing-migration.md)。
- 不要为通过前提而新建同名 `ALIYUN::DRDS::Account`，或改用实例级账号资源替代 RDS 权限核对；实例级账号资源不管理底层 RDS 权限。
- 建库资源官方 `Fn::GetAtt` 为无，不能用返回属性验证迁入结果；创建后读取库属性按先创建、再同库名查询并建立依赖处理，见[创建与查询操作决策](knowledge://clouds/aliyun/products/polardbx/database-operations.md)。

## 复核要点

- 逐实例库清单：每个 `DbInstanceId` 及其全部 `ShardDbName`，无缺项。
- 权限覆盖：每个“底层 RDS 实例＋库名”组合均给出覆盖证据，未把账号存在或部分授权计入覆盖。
- 证据记录：账号名、实例 ID、库名、权限来源与核对时间可回读，密码不入档。
- 上限判定：实例数不超过 5，每实例库数不超过 5。
- 停手条件：任一缺失时先停手核实，而不是同名新建、改模板或删旧库。

## 容易踩什么坑

- 只确认账号名存在就提交垂直拆分建库。
- 把部分 RDS 库已授权当作“所有相应数据库”已覆盖。
- 只看第一项、只数总库数或只写“若干实例”，就当作逐实例逐库核对。
- 实例超过 5 个或单实例超过 5 个库时仍声明一个 `ALIYUN::DRDS::DrdsDB`。
- 用同名新建、修改模板或删除旧库代替逐项核实与接管判定。
- 为通过前提而新建同名 `ALIYUN::DRDS::Account`，或改用实例级账号资源替代 RDS 权限核对。
- 把产品兼容/升级说明、在线访问成功或数据源查询结果当迁入可行性证据。
- 混用 `DrdsInstanceId`、`DbInstanceId` 与 `DrdsDatabaseName`：三者分别指向 DRDS 实例、底层 RDS 实例与库名。

资料：[`ALIYUN::DRDS::DrdsDB` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-drds-drdsdb#concept-1995583) · [`ALIYUN::DRDS::Account` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-drds-account) · [PolarDB-X 产品说明](https://help.aliyun.com/zh/polardb/polardb-for-xscale/what-is-polardb-for-xscale/)。返回 [PolarDB-X 产品入口](knowledge://clouds/aliyun/products/polardbx/polardbx.md)。
