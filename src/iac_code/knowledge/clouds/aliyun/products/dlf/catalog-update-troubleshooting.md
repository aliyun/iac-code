# 数据目录变更与配置排查（DLF Catalog）

何时采用：栈更新时想更换数据目录命名空间标识 `CatalogId`、纠正初建时误填的标识，或只想调整目录描述、存储位置、负责人而需确认能否原地更新。类型选型见[DLF 产品入口](knowledge://clouds/aliyun/products/dlf/dlf.md)；创建期的字段约束与取值模式见[创建与维护数据目录](knowledge://clouds/aliyun/products/dlf/catalog-create-maintain.md)。

本页结论仅适用于 `ALIYUN::DLF::Catalog`，依据是官方属性表的「必须」与「允许更新」列（[官方 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dlf-catalog)）。`ALIYUN::DataLakeFormation::Catalog` 的可更新性离线官方材料未给出，不得套用本页结论，更新前先查[该类型官方 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datalakeformation-catalog) 的「允许更新」列。

## 逐项可更新性（官方属性表）

| 属性 | 必填 | 允许更新 |
| --- | --- | --- |
| `CatalogId` | 是 | 否 |
| `Description` | 否 | 是 |
| `LocationUri` | 否 | 是 |
| `Owner` | 否 | 是 |

`CatalogId` 是数据库分类命名空间，官方描述默认使用阿里云账号 ID；`LocationUri` 的属性表示例为 `/hdfs/hivedb/data`（常见示例，不是校验白名单）。「必填」与「允许更新」是独立的两列：`CatalogId` 必填但不能更新，不要混为一谈。

## 按变更内容分流处置

1. **仅改 `Description`、`LocationUri`、`Owner`**（一项或多项）：三者官方均标注「允许更新」，可直接修改资源 `Properties` 中对应属性后走栈原地更新，原地生效，无需新建目录。
2. **变更涉及 `CatalogId`**（更换命名空间标识，或纠正初建误填的标识）：该属性必填且官方标注不允许更新，不应期望原地更新生效。在模板层面按新建目录处理：以新的目标 `CatalogId` 声明目录，并把下游指向旧标识的部分同步调整为新目录，包括参数取值、`Ref` / `Fn::GetAtt` 引用、输出及使用旧命名空间的引擎侧库表配置，不要当作普通属性修改。官方属性表仅标注「不允许更新」，未描述栈更新对该属性的具体处置行为（报错或替换资源），不要断言「一定自动重建」，以实际栈更新结果与官方文档为准；旧目录及其元数据、数据的去留与迁移方式官方摘录未说明，变更前需按业务另行评估，不要假设自动迁移或自动清理。
3. **填写或更换标识前先确认目标命名空间**：`CatalogId` 的默认语义是阿里云账号 ID，且在 ROS 中该属性必填，不要依赖默认值语义推断实际指向的目录。无论新建还是纠正，先确认目标命名空间再写入取值，避免误用账号 ID 或再次误填而只能按新建目录处置。

## 离线核对步骤（对照官方「允许更新」列）

1. 取得官方属性表：离线环境使用随任务提供的官方摘录，或官方页面 https://help.aliyun.com/zh/ros/developer-reference/aliyun-dlf-catalog 。注意 ROS `GetResourceType` 属性摘要只给出必填、`AllowedPattern` 等约束，不含「允许更新」列，不能据它判断可更新性。
2. 对本次变更涉及的每个属性，在属性表中定位对应行，逐项读取「必须」与「允许更新」两列：`CatalogId` 为「是 / 否」；`Owner`、`LocationUri`、`Description` 均为「否 / 是」。以目标类型自身的属性表为准，不凭记忆、字段名或其他类型推断。
3. 按列值分流：涉及属性全部「允许更新」→ 走原地更新分支；任一「不允许更新」（即 `CatalogId`）→ 走新建目录分支，并检查下游 `Ref` / `Fn::GetAtt` 引用与输出是否已同步调整。
4. 同时核对「必须」列与描述：确认必填项不缺失，`CatalogId` 默认语义为阿里云账号 ID。
5. 摘录被截断、未含「允许更新」列或与官方页面不一致时，不推断缺失约束，以官方页面完整属性表为准，并在交付说明中注明差异。

## 易错边界

- 把改 `CatalogId` 当成普通改名，期望原地更新生效。
- 用本页结论类推 `ALIYUN::DataLakeFormation::Catalog` 的 `Name` 可更新性（该类型离线材料未核实）。
- 因 `GetResourceType` 摘要缺少「允许更新」列，反推属性「不可更新」。
- 新标识仍须满足 `CatalogId` 的 `AllowedPattern`，模式细节见[创建与维护数据目录](knowledge://clouds/aliyun/products/dlf/catalog-create-maintain.md)；不要把 `LocationUri` 常见示例当作校验白名单。
- 离线核对仅覆盖模板声明与属性约束；实际更新行为、权限与数据迁移不在离线核对范围内，核对通过不代表栈更新已执行成功。
