# PolarDB-X 既有垂直拆分库迁入模板前的权限与清单核对

迁移 PolarDB-X 1.0 垂直拆分库前，逐实例逐库核实 `AccountName` 的访问权限和 `InstDbName` 清单。依据 [`ALIYUN::DRDS::DrdsDB` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-drds-drdsdb#concept-1995583)。

即便清单和权限都满足，仍需确认目标环境存在已核实的导入/接管或等效流程；本页只提供迁入前核对，不证明切换可无损完成。

## 相关操作

新库见[拆分方式选型](knowledge://clouds/aliyun/products/polardbx/database-sharding.md)。迁入前记录[迁移前只读基线核对](knowledge://clouds/aliyun/products/polardbx/migration-baseline-semantics.md)，按[变更可行性排查](knowledge://clouds/aliyun/products/polardbx/database-update-decisions.md)确认字段限制。账号接管见[既有账号配置迁移与旧账号保护](knowledge://clouds/aliyun/products/polardbx/account-existing-migration.md)。

## 迁入前逐项核对

1. **固定对象与字段**：记录 `DrdsInstanceId`、`DbName`、`Type=VERTICAL`、`InstDbName` 与 `AccountName`。`DrdsInstanceId` 是 PolarDB-X/DRDS 实例 ID，底层 RDS 实例 ID 只出现在 `InstDbName` 的 `DbInstanceId` 中，两者不能互换。
2. **建立逐实例逐库清单**：按 `InstDbName` 结构列出每个 `DbInstanceId` 与其 `ShardDbName` 的全部库名，形成“实例 → 库”完整清单；两个子字段均必填，缺一项即清单不完整。数量判定：实例不超过 5 个，每个实例的库不超过 5 个；超限先与库的所属方确定拆分或分组方案，不把超限清单硬塞进一个建库资源。只看第一项、只数总库数或只写“若干实例”都不构成核对。
3. **逐实例逐库证明权限覆盖**：对清单中每个“底层 RDS 实例＋库名”组合，逐一取得所引用既有 `AccountName` 具备该库访问权限的证据；账号名存在、账号可登录或仅部分库已授权都不构成覆盖。授权在 RDS 侧预先完成，`ALIYUN::DRDS::DrdsDB` 与 `DATASOURCE::DRDS::DrdsDB` 都不创建账号、不授权、也不校验该前提。
4. **记录非密钥证据**：为每个组合记录账号名、实例 ID、库名、权限来源与核对时间；密码不入模板、输出或本文档。官方 DrdsDB 正文未给出具体权限名，具体权限名按账号与数据库管理资料核对，不在本页推断。
5. **任一缺失先停手**：任一组合无权限、清单无法建立、数量超限或证据缺失时，先停手核实（账号与底层存储的所属方、官方账号与数据库管理资料、目标环境），不提交模板；未决点按[官方资料核对与未决边界](knowledge://clouds/aliyun/products/polardbx/lookup-order-and-retry.md)记录。不以同名新建、修改模板或删除旧库代替逐项核实与接管判定。
6. **回读不可更新边界**：迁入后要调整 `Type`、`InstDbName`（含 `DbInstanceId`、`ShardDbName`）、`AccountName` 等配置时，官方“允许更新”列均为“否”，不能靠改属性原地生效；逐项判定与替代路径见[变更可行性排查](knowledge://clouds/aliyun/products/polardbx/database-update-decisions.md)。
7. **保护既有库与访问路径**：迁入与切换未完成前，不删除、不重建既有库，也不中断原访问路径。`DATASOURCE::DRDS::DrdsDB` 可先按官方释义记录只读基线，但它没有实例 ID 输入，也不证明账号权限、清单上限或无损迁移，基线核对见[迁移前只读基线核对](knowledge://clouds/aliyun/products/polardbx/migration-baseline-semantics.md)。

## 接管证据的边界

- 产品兼容说明、标准版原地升级企业版等属产品/实例层能力，不证明既有库可被建库资源接管；层级分界见[产品形态分层判断](knowledge://clouds/aliyun/products/polardbx/product-form-decisions.md)。
- `AccountName` 只引用既有账号名；用 [`ALIYUN::DRDS::Account`](https://help.aliyun.com/zh/ros/developer-reference/aliyun-drds-account) 同名新建不等于既有账号被接管，也不自动补齐逐实例逐库权限，账号接管判定见[既有账号配置迁移与旧账号保护](knowledge://clouds/aliyun/products/polardbx/account-existing-migration.md)。
- 不要为通过前提而新建同名 `ALIYUN::DRDS::Account`，或改用实例级账号资源替代 RDS 权限核对；实例级账号资源不管理底层 RDS 权限。
- 建库资源官方 `Fn::GetAtt` 为无，不能用返回属性验证迁入结果；创建后读取库属性按先创建、再同库名查询并建立依赖处理，见[创建与查询操作决策](knowledge://clouds/aliyun/products/polardbx/database-operations.md)。

资料：[`ALIYUN::DRDS::DrdsDB` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-drds-drdsdb#concept-1995583) · [`ALIYUN::DRDS::Account` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-drds-account) · [PolarDB-X 产品说明](https://help.aliyun.com/zh/polardb/polardb-for-xscale/what-is-polardb-for-xscale/)。
