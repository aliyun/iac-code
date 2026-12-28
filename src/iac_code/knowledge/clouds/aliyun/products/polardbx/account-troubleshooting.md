# PolarDB-X 实例级账号常见故障与配置排查

核对本栈模板和栈事件，按账号来源和失败阶段排查。约束见[`ALIYUN::DRDS::Account` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-drds-account)。建库、查库故障见[DrdsDB 故障排查](knowledge://clouds/aliyun/products/polardbx/drdsdb-troubleshooting.md)。

## 确认账号归属与操作阶段

- 账号由其他栈管理或归属未明时，先按[既有账号迁移](knowledge://clouds/aliyun/products/polardbx/account-existing-migration.md)核实接管能力。

- 尚未提交，需判断能否修改字段时，查[账号变更可行性](knowledge://clouds/aliyun/products/polardbx/account-update-decisions.md)。
- 已失败或更新未生效时，先检查模板。修正后仍失败、事件未指明原因或涉及环境状态时，再核实实例、账号与授权。

## 甲类：模板错误与修正

| 失败现象/检查点 | 违反的官方约束 | 下一步动作 | 停手条件 |
| --- | --- | --- | --- |
| **选型**：栈内没有创建账号的资源：实例级账号需求被写成 `DATASOURCE::DRDS::DrdsDB` 只读查库或 `ALIYUN::DRDS::DrdsDB` 建库资源 | 实例级账号由 `ALIYUN::DRDS::Account` 创建；建库资源不创建账号，数据源只读查库 | 属选型错误：改回本资源并按官方结构补齐四项必填与子项后重试，不用追加查询顶替创建 | 改回并补齐后仍失败转乙类，不靠换资源或删输出绕过 |
| **必填与结构**：四项必填任一缺失（清单见账号变更页）；或 `DbPrivileges` 为空列表、超过 1000 项、子项缺 `DbName`/`Privilege`。可选 `Description` 缺失不属必填缺失，不猜默认备注 | 项数与子项约束见账号变更页；`Description` 官方“必须”列为否 | 按官方结构修正必填、子项与项数后重试 | 补齐并逐项回读后仍同样失败，转乙类核实，不继续盲改 |
| **变更路径**：改 `DrdsAccountName`、`InstanceId`、`DbPrivileges` 列表（增删授权库、换库名）或子项 `DbName` 后提交栈更新，期望原地生效 | 这些字段“允许更新：否”，可改项见账号变更页 | 属变更路径错误，不是环境或拼写问题：恢复不可更新字段原值，或先定已核实的替代路径再改模板；不原样反复提交，混入“否”项不因含“是”项整体放行 | 替代路径未核实前不提交，不臆测替换或重建行为 |
| **Privilege 取值**：子项 `Privilege` 写成官方取值说明列出之外的拼写、大小写变体或自造别名，而业务意图对应某个列出取值 | 官方取值说明列出 `R`（读取）、`W`（写入）、`DDL`（数据定义）、`DML`（数据操作） | 改为列出取值后重试，完整定义查官方资源定义。该列表是取值说明而非完整枚举校验白名单：业务确需列出之外的取值或组合表达时转乙类，不臆造取值，也不断言不支持 | 涉及组合写法或包含关系转乙类停手查证，不自造取值 |
| **绑定与类型**：`DbPrivileges` 误绑业务/交付/生命周期开关或另一资源的输入，或把列表写成字符串 | `DbPrivileges` 为 List；逐属性绑定，开关只作 `Condition` 或输出条件 | 改绑承载授权列表的 `Json` 参数（不用 String），逐个核对属性绑定、`Ref` 与下游引用：本资源实例是 `InstanceId` 不是 `DrdsInstanceId`，账号名是 `DrdsAccountName` 不是建库的 `AccountName`，`DrdsDatabaseName`/`RefreshOptions` 是数据源输入、本资源没有。字段类型与数据源输入清单见[能力与 Schema 边界](knowledge://clouds/aliyun/products/polardbx/capabilities.md) | 改绑后仍失败转乙类；不删输出、不换资源、不改属性名绕过判定 |
| **输出引用**：要求读取返回属性时，误套建库“无返回”、以输入回显冒充返回，或试图经 `Fn::GetAtt` 读回 `Password`/`InstanceId` | 账号返回清单见账号变更页，不含 `Password`、`InstanceId`；官方只给出返回清单，未规定输出必须经 `Fn::GetAtt` | 按账号返回清单改绑 `Fn::GetAtt`，清单外属性按官方定义核对后去掉或改绑该输出，不猜未列出的返回属性。不把读回密码当创建或迁移的核对路径 | 修正后仍失败转乙类，不猜未列出的返回属性；不整体删输出、换资源或改属性名绕过判定 |

甲类修正边界：修正不放宽官方必填、结构或取值约束，不硬编码密码明文；修正后按官方约束逐项复核再提交。

## 乙类：环境与更新行为核实

| 现象/疑点 | 官方正文状态 | 停手条件与核实动作 |
| --- | --- | --- |
| **实例存在**：`InstanceId` 指向的实例是否真实存在、状态可用 | 未说明实例不存在或不可用时的失败行为 | 向控制台或管理该实例的栈核实实例存在且 ID 无误，再决定是否重试；模板不证明实例库存，不靠反复更换实例参数试探存在性 |
| **库存在**：子项 `DbName` 指向的目标库是否存在 | 未说明库不存在时的行为；本资源只声明权限，不建库 | 先核实库已存在（可用 `DATASOURCE::DRDS::DrdsDB` 只读查询核对）；同栈先建库再授权时核对显式依赖已建立，规则见[创建与查询操作决策](knowledge://clouds/aliyun/products/polardbx/database-operations.md)。未核实前不反复提交授权 |
| **同名账号**：实例上已有同名账号时，新建会被导入、接管还是冲突失败 | 未说明同名账号行为 | 停手，按[既有账号迁移](knowledge://clouds/aliyun/products/polardbx/account-existing-migration.md)三分类核实所有权与接管能力后再定路径；不反复提交同名新建，不删除、禁用或轮换旧账号来“腾位” |
| **权限组合**：单个 `Privilege` 能否组合多值、`W` 是否含 `R`、`DDL` 与 `DML` 的包含关系，一个库需要多种权限时如何表达 | 只给出四个单值释义，未说明组合与包含关系 | 停手，不自造组合字符串当取值、不猜包含关系；查官方账号管理资料或目标环境核实后再定表达 |
| **口令规则**：`Password` 已按必填与 String 绑定、模板无其他硬约束违反，创建或改密仍被拒 | 官方属性表 `Password` 的“约束”列为无，资源定义未给出口令长度、复杂度或字符集规则 | 停手，向控制台账号管理或管理该实例的栈核实该实例口令规则后再定取值；不反复猜改密码试探，不硬编码口令明文，也不改用建库资源的 `Password` 字段 |
| **更新未生效（字段可更新）**：只改官方标“是”的 `Password`/`Description`，无硬约束违反，提交更新后仍未生效 | 官方标允许更新，但未说明生效时延、失败表现与校验细节 | 先确认本次改动未混入“否”项、属性绑定与下游引用未变，再核实栈更新事件与资源状态——生效以此为准；未核实前不反复提交，不删旧账号重建 |
| **仅改既有授权项**：`Privilege` 的更新行为：列表整体“否”与子项“是”的优先关系、生效范围与失败表现 | 未说明二者优先关系 | 停手，按[账号变更可行性](knowledge://clouds/aliyun/products/polardbx/account-update-decisions.md)的边界节保留两项原文标注，用目标环境实时 `GetResourceType` 与官方定义核对；未核实前不提交，不预写报错、替换或重建行为 |

乙类核实途径与停手条件：经官方资源定义与账号管理资料、目标环境实时 `GetResourceType`、控制台或管理栈逐项核实；核实途径与未决处理按[官方资料核对](knowledge://clouds/aliyun/products/polardbx/lookup-order-and-retry.md)。核实完成前不提交更新、不删除或改动旧账号及其授权，不改绑绕过、不放宽校验或补猜默认值；记录未核实点后再继续。

## 与相邻资源的边界

- `ALIYUN::DRDS::DrdsDB` 建库不建账号、`DATASOURCE::DRDS::DrdsDB` 只读查库且不回填账号配置，`AccountName`/`Password` 与可更新结论不能与本资源互套；`Host` 是数据库访问地址，不是账号名或实例 ID。

资料：[`ALIYUN::DRDS::Account` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-drds-account)。
