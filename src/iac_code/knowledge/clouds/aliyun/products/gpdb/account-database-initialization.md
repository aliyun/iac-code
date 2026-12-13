# 在已有 GPDB 实例上初始化账号和数据库

本专题覆盖用 ROS 在已存在的 AnalyticDB PostgreSQL 实例上管理 `ALIYUN::GPDB::Account` 与 `ALIYUN::GPDB::Database`：创建账号、创建数据库并指定属主，以及两者组合时的依赖选择。字段约束以 [Account 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-gpdb-account#concept-768399e) 与 [Database 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-gpdb-database) 为准；其他部署模式的条件必填项也以对应资源定义为准。

## 何时采用

- 目标实例已经存在，需要为业务初始化访问账号、数据库或账号加数据库的组合，并希望纳入资源栈管理。
- 数据库需要明确的属主账号，且该账号已存在或可由同模板创建。
- 需要用同一实例 ID 将账号和数据库绑定到同一 AnalyticDB PostgreSQL 实例。
- 需要区分高权限账号和普通账号：默认 `AccountType` 为 `Super`；需要普通账号时显式设置为 `Normal`。两者的完整权限差异以产品账号文档或实例控制台为准，本页不推断。

不适用：实例尚未创建、需要调整实例规格或网络，或目标资源不是上述两类 ROS 资源；此时应查询对应产品操作文档和资源 schema。

## 复用已有账号还是同栈创建

- **同栈创建账号和数据库**：数据库 `Owner` 引用同模板账号资源输出的 `AccountName`，例如 `"Owner": {"Fn::GetAtt": ["<账号逻辑ID>", "AccountName"]}`。该属性引用会表达两资源的先后关系，账号先创建、数据库后创建，不依赖资源在模板中的声明顺序。
- **复用已有账号**：`Owner` 使用参数或既有值，不引用同模板账号资源。此时数据库不因账号资源的存在而自动依赖它；应确认账号已存在于同一实例且满足属主要求。
- **只需数据库**：仍必须提供 `DBInstanceId`、`DatabaseName` 和 `Owner`；没有账号资源时，属主只能来自已有账号或调用方明确提供的值。
- **只需账号**：只声明 `ALIYUN::GPDB::Account`，不要用 `ALIYUN::GPDB::Database` 表示一个已经存在的数据库。
- **已有实例**：`DBInstanceId` 始终指向已有实例，或由同模板中创建实例的资源返回；不要用 Account 或 Database 资源代替实例资源。

## 资源依赖与属性层级

- 两类资源都必填 `DBInstanceId`，且实例必须已存在；实例详情可调用 `DescribeDBInstances` 查询。
- 同一实例上的账号和数据库应使用相同实例 ID；不同实例 ID 会导致账号和数据库落在不同实例上。
- 两类资源的属性均直接位于各自 `Properties` 下，无嵌套配置对象或列表项；不要把 API 或 SDK 参数名推断为 ROS 层级。

## 影响创建与配置的字段

### 账号

`ALIYUN::GPDB::Account` 必填 `AccountName`、`AccountPassword`、`DBInstanceId`；`AccountType` 可选且仅允许 `Super` / `Normal`。这些属性均为字符串。

- `AccountName` 官方 `AllowedPattern` 为 `^(?!root$)(?!gp)[a-z][a-z0-9_]{0,14}[a-z0-9]$`：以小写字母开头、以小写字母或数字结尾，可包含小写字母、数字和下划线，长度 2–16；不能为 `root`，也不能以 `gp` 开头。
- `AccountPassword` 官方模式要求长度 8–32，至少包含大写字母、小写字母、数字、特殊字符四类中的三类；逐字模式为 `^(?=.*[a-zA-Z])(?=.*[a-z0-9])(?=.*[a-z!@#$%^&*()_+=-])(?=.*[A-Z0-9])(?=.*[A-Z!@#$%^&*()_+=-])(?=.*[0-9!@#$%^&*()_+=-])[a-zA-Z0-9!@#$%^&*()_+=-]{8,32}$|^$`。模式含允许空字符串的分支，但该属性必填，不能因正则允许空值而提交空密码。
- 可用 `Fn::GetAtt` 引用的输出仅为 `AccountName`、`DBInstanceId`；`AccountPassword`、`AccountType`、`AccountDescription` 是输入属性，不是官方输出。

### 数据库

`ALIYUN::GPDB::Database` 必填 `DBInstanceId`、`DatabaseName`、`Owner`；`CharacterSetName`、`Collate`、`Ctype` 可选。这些属性均为字符串。

- `Owner` 是数据库属主账号名，不是账号资源的逻辑 ID，也不是实例 ID。使用同模板新建账号时优先引用其 `AccountName` 输出；使用既有账号时确认账号名与目标实例匹配。官方摘要未给出 `Owner` 的账号类型限制，不要把高权限或普通账号写成白名单。
- `CharacterSetName` 默认 `UTF8`，仅业务明确需要其他字符集时显式设置；官方摘要未提供完整取值枚举，具体值查询资源 schema。
- `Collate` 影响字符串比较/排序，`Ctype` 影响字符分类和大小写转换规则；应与业务排序、比较和大小写处理要求一起决策。具体可用值及与字符集的组合限制官方摘要未覆盖，查询资源 schema 或产品文档。
- `DatabaseName` 的细化命名规则官方摘要未覆盖；需要时查询 Database schema，不得推断。
- 可用 `Fn::GetAtt` 引用的输出为 `AccessPrivilege`、`CharacterSetName`、`Collate`、`ConnLimit`、`Ctype`、`DBInstanceId`、`DatabaseName`、`Description`、`Owner`、`Size`、`TableSpace`。其中 `AccessPrivilege`、`ConnLimit`、`Size`、`TableSpace` 只出现在输出列表中，不代表可输入属性。

## 容易踩的坑

- 实例不存在或 `DBInstanceId` 指向错误实例时，账号或数据库无法落到目标实例。
- `Owner` 指向尚未创建或不属于同一实例的账号，会导致数据库创建失败或属主不符合预期。
- 账号名、密码不满足官方 `AllowedPattern`，或 `AccountType` 不在 `Super` / `Normal` 内，会在校验或创建阶段失败。
- `Collate`、`Ctype`、`CharacterSetName` 的取值必须与实例和数据库能力兼容；官方摘录未提供完整枚举，不能凭常见值推断。
- 可选字段仅在业务要求或条件必填时写入；用户明确要求某个等于默认值的取值时，仍应显式写入对应属性。
- 不要为了“显式完整”而主动补齐可选默认值，如 `AccountType: Super`、`CharacterSetName: UTF8`；只有业务需要非默认值或用户明确要求时才写入。
- 官方输出列表与输入属性不是同一集合；引用前先确认目标在输出列表中。

## 官方来源

- `ALIYUN::GPDB::Account` 资源定义：<https://help.aliyun.com/zh/ros/developer-reference/aliyun-gpdb-account#concept-768399e>
- `ALIYUN::GPDB::Database` 资源定义：<https://help.aliyun.com/zh/ros/developer-reference/aliyun-gpdb-database>
- AnalyticDB 产品指南：<https://help.aliyun.com/zh/analyticdb/>
