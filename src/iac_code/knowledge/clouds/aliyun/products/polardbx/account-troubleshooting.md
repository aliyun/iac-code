# PolarDB-X 实例级账号常见故障与配置排查

本页处理在已有 PolarDB-X 1.0（DRDS）实例上用 `ALIYUN::DRDS::Account` 创建或更新实例级账号时栈操作失败、资源报错或更新不生效的排查：先把失败现象分流到**模板侧硬约束违反**（可修正后重试）或**环境侧未核实项**（停手核实），再决定下一步动作，避免把环境未核实问题当参数错误反复改模板重试，或误删旧账号。产品入口见 [PolarDB-X 产品入口](knowledge://clouds/aliyun/products/polardbx/polardbx.md)。硬约束逐项依据 [`ALIYUN::DRDS::Account` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-drds-account) 的属性表、`DbPrivileges` 子属性表与返回值一节；官方正文未说明的行为本页不预写报错文案，也不臆测结果。

## 何时采用

- 创建或更新实例级账号的栈操作失败、资源报错，或提交更新后不生效，需要判断下一步是改模板重试还是停手核实。
- 账号资源出现输入绑定、参数类型或输出引用错误，需要按账号资源自身的字段与返回清单定位，而不是套用建库或数据源结论。
- 怀疑目标实例或授权库不存在、实例上已有同名账号、权限取值组合或口令规则不明，导致操作失败或结果不确定。
- 提交前的逐项可更新性判定读[账号创建与变更可行性](knowledge://clouds/aliyun/products/polardbx/account-update-decisions.md)；本页只做失败发生后的归因分流。
- 不适用：建库与只读查库故障见[DrdsDB 常见故障与配置排查](knowledge://clouds/aliyun/products/polardbx/drdsdb-troubleshooting.md)；既有账号迁入三分类与旧账号保护见[既有账号配置迁移与旧账号保护](knowledge://clouds/aliyun/products/polardbx/account-existing-migration.md)；官方资料临时不可用的重试边界见[官方资料核对与未决边界](knowledge://clouds/aliyun/products/polardbx/lookup-order-and-retry.md)。

## 分流顺序：先硬约束，后环境未核实

1. **先逐项核对甲类硬约束**：资源选型、必填与结构、变更路径、权限取值、绑定与类型、输出引用。命中即模板侧问题，修正并逐项回读后提交一次。
2. **甲类全部通过仍失败，或现象指向环境状态与官方未说明行为（乙类）**：停手核实，停止提交更新，不删除或禁用旧账号；不把失败归因成参数拼写继续改模板。
3. **同一失败在修正后复现**：不再盲改或连续重试，转乙类核实目标环境并记录未核实点。

实例或库不存在时的失败表现、同名账号被导入还是冲突、权限组合与包含关系、口令长度与复杂度规则、列表整体与子项更新的优先关系，官方正文均未说明；核实前不预写报错，也不推断导入、接管或重建结果。

报错未点名原因时，先记录失败操作并比较前后模板：缺项、结构、类型、属性名或返回属性不匹配按甲类核对；更新不生效先查是否改了不可更新字段；仍无线索只记为乙类待核实，不直接断言环境故障。

## 甲类：模板违反官方硬约束（修正后重试）

| 失败现象/检查点 | 违反的官方约束 | 下一步动作 | 停手条件 |
| --- | --- | --- | --- |
| 栈内没有创建账号的资源：实例级账号需求被写成 `DATASOURCE::DRDS::DrdsDB` 只读查库或 `ALIYUN::DRDS::DrdsDB` 建库资源 | 实例级账号由 `ALIYUN::DRDS::Account` 创建；建库资源不创建账号，数据源只读查库 | 属模板侧选型错误：改回本资源并按官方结构补齐四项必填与子项后重试，不用追加查询顶替创建 | 改回并补齐后仍失败转乙类，不靠换资源或删输出绕过 |
| 四项必填任一缺失：`InstanceId`、`DrdsAccountName`、`Password`、`DbPrivileges`；或 `DbPrivileges` 为空列表、超过 1000 项、子项缺 `DbName`/`Privilege`。可选 `Description` 缺失不属必填缺失，不为补齐而猜默认备注 | 四项必填；`DbPrivileges` 长度 1–1000，子项 `DbName`、`Privilege` 必填；`Description` 官方“必须”列为否 | 按官方结构修正必填、子项与项数后重试；字段含义见[账号创建与变更可行性](knowledge://clouds/aliyun/products/polardbx/account-update-decisions.md) | 补齐并逐项回读后仍同样失败，转乙类核实，不继续盲改 |
| 改 `DrdsAccountName`、`InstanceId`、`DbPrivileges` 列表（增删授权库、换库名）或子项 `DbName` 后提交栈更新，期望原地生效 | 这些字段“允许更新：否”；仅 `Password`、`Description` 与子项 `Privilege` 标“是” | 属变更路径错误，不是环境或拼写问题：恢复不可更新字段原值，或先定已核实的替代路径再改模板；不原样反复提交。一次更新混入“否”项时，不因含“是”项整体放行 | 替代路径未核实前不提交，不臆测替换或重建行为 |
| 子项 `Privilege` 写成官方取值说明列出之外的拼写、大小写变体或自造别名，而业务意图对应某个列出取值 | 官方取值说明列出 `R`（读取）、`W`（写入）、`DDL`（数据定义）、`DML`（数据操作） | 改为列出取值后重试，完整定义查[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-drds-account)。该列表是取值说明而非完整枚举校验白名单：业务确需列出之外的取值或组合表达时转乙类，不臆造取值，也不断言不支持 | 涉及组合写法或包含关系转乙类停手查证，不自造取值 |
| `DbPrivileges` 误绑业务/交付/生命周期开关或另一资源的输入，或把列表写成字符串 | `DbPrivileges` 为 List；逐属性绑定，开关只作 `Condition` 或输出条件 | 改绑承载授权列表的 `Json` 参数（不用 String），逐个核对调用方的明确绑定、`Ref` 与下游引用：本资源实例是 `InstanceId` 不是 `DrdsInstanceId`，账号名是 `DrdsAccountName` 不是建库的 `AccountName`，`DrdsDatabaseName`/`RefreshOptions` 是数据源输入、本资源没有。通用绑定、命名与参数键规则见[能力与 Schema 边界](knowledge://clouds/aliyun/products/polardbx/capabilities.md)，不在此重复 | 改绑后仍失败转乙类；不删输出、不换资源、不改属性名绕过判定 |
| 要求读取返回属性时，误套建库“无返回”、以输入回显冒充返回，或试图经 `Fn::GetAtt` 读回 `Password`/`InstanceId` | 账号返回清单为 `DbPrivileges`、`Description`、`DrdsAccountName`、`Host`、`AccountType`，不含 `Password`、`InstanceId`；官方只给出返回清单，未规定输出必须经 `Fn::GetAtt` | 按账号返回清单改绑 `Fn::GetAtt`，清单外属性核对调用方意图与官方定义后去掉或改绑该输出；调用方明确指定 `Ref` 或其他引用目标时按其约定逐项核对，不擅自改写。不把读回密码当创建或迁移的核对路径。与建库（无返回）、数据源返回清单的区分见[账号创建与变更可行性](knowledge://clouds/aliyun/products/polardbx/account-update-decisions.md) | 修正后仍失败转乙类，不猜未列出的返回属性；不整体删输出、换资源或改属性名绕过判定 |

甲类重试边界：修正不放宽官方必填、结构或取值约束，不弱化 `NoEcho`、不硬编码密码明文来绕过失败；修正后逐项回读再提交一次。模板已逐项满足上述硬约束、同一失败仍复现时，停止继续盲改模板，转入乙类核实。

## 乙类：官方未说明的环境与语义项（停手核实）

| 现象/疑点 | 官方正文状态 | 停手条件与核实动作 |
| --- | --- | --- |
| `InstanceId` 指向的实例是否真实存在、状态可用 | 未说明实例不存在或不可用时的失败行为 | 向控制台或管理该实例的栈核实实例存在且 ID 无误，再决定是否重试；模板不证明实例库存，不靠反复更换实例参数试探存在性 |
| 子项 `DbName` 指向的目标库是否存在 | 未说明库不存在时的行为；本资源只声明权限，不建库 | 先核实库已存在（可用 `DATASOURCE::DRDS::DrdsDB` 只读查询核对）；同栈先建库再授权时核对显式依赖已建立，规则见[创建与查询操作决策](knowledge://clouds/aliyun/products/polardbx/database-operations.md)。未核实前不反复提交授权 |
| 实例上已有同名账号时，新建会被导入、接管还是冲突失败 | 未说明同名账号行为 | 停手，按[既有账号配置迁移与旧账号保护](knowledge://clouds/aliyun/products/polardbx/account-existing-migration.md)三分类核实所有权与接管能力后再定路径；不反复提交同名新建，不删除、禁用或轮换旧账号来“腾位” |
| 单个 `Privilege` 能否组合多值、`W` 是否含 `R`、`DDL` 与 `DML` 的包含关系，一个库需要多种权限时如何表达 | 只给出四个单值释义，未说明组合与包含关系 | 停手，不自造组合字符串当取值、不猜包含关系；查官方账号管理资料或目标环境核实后再定表达 |
| `Password` 已按必填与 String 绑定、模板无其他硬约束违反，创建或改密仍被拒 | 官方属性表 `Password` 的“约束”列为无，资源定义未给出口令长度、复杂度或字符集规则 | 停手，向控制台账号管理或管理该实例的栈核实该实例口令规则后再定取值；不反复猜改密码试探，不弱化 `NoEcho` 或硬编码明文，也不改用建库资源的 `Password` 字段 |
| 仅改既有授权项 `Privilege` 的更新行为：列表整体“否”与子项“是”的优先关系、生效范围与失败表现 | 未说明二者优先关系 | 停手，按[账号创建与变更可行性](knowledge://clouds/aliyun/products/polardbx/account-update-decisions.md)的边界节保留两项原文标注，用目标环境实时 `GetResourceType` 与官方定义核对；未核实前不提交，不预写报错、替换或重建行为 |

乙类核实途径与停手条件：经官方资源定义与账号管理资料、目标环境实时 `GetResourceType`、控制台或管理栈逐项核实；联网与临时失败的重试边界按[官方资料核对与未决边界](knowledge://clouds/aliyun/products/polardbx/lookup-order-and-retry.md)（临时失败只重试一次、解析失败即止、失败不改已核实结论）。核实完成前不再提交栈更新，不删除或改动旧账号及其授权，不改绑其他属性绕过，不放宽校验或补猜默认值；记录未核实点，核实后再继续。

## 与相邻资源的边界

- `ALIYUN::DRDS::DrdsDB` 创建数据库，不创建实例级账号；其 `AccountName`/`Password` 与账号资源的字段和可更新结论不能互套。
- `DATASOURCE::DRDS::DrdsDB` 只读查库，可核对库存在与库属性，但不提供账号接管或账号配置回填。
- 账号返回属性 `Host` 是数据库访问地址，不是账号名或实例 ID；模板与栈操作成功不证明实例库存、账号权限或运行时健康。

## 容易踩什么坑

- 环境未核实却当参数错误反复改模板重试，或删旧账号“腾位”。
- 把子项 `Privilege` 的“是”当整个 `DbPrivileges` 可原地更新。
- 把 `R`/`W`/`DDL`/`DML` 取值说明当校验白名单，或臆造组合取值、猜包含关系。
- 套用建库“无返回”或数据源返回清单，或借用另一资源的输入。
- 经 `Fn::GetAtt` 读回 `Password` 验证创建或迁移。
- 把“官方未说明”写成“官方确认不支持/不可接管”。
- 为绕过失败弱化 `NoEcho`、硬编码明文、放宽必填，或删输出、换资源、改属性名。
- 把一次创建成功当实例、库与授权全部健康。

资料：[`ALIYUN::DRDS::Account` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-drds-account)。返回 [PolarDB-X 产品入口](knowledge://clouds/aliyun/products/polardbx/polardbx.md)。
