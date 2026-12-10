# 在既有实例上初始化账号与数据库

[返回 GPDB 产品入口](knowledge://clouds/aliyun/products/gpdb/gpdb.md)

本专题说明何时用 `ALIYUN::GPDB::Account` 创建数据库账号、何时用 `ALIYUN::GPDB::Database` 创建业务数据库，以及如何处理属主依赖和字段边界。两个资源都不创建实例，也不处理实例规格、网络、存储或备份等实例层变更。

## 何时采用

- 需要为既有实例建立访问身份时，使用 `ALIYUN::GPDB::Account`。默认创建高权限账号；业务需要权限受控的普通账号时，显式设置 `AccountType` 为 `Normal`。
- 需要在既有实例上创建业务库并指定属主时，使用 `ALIYUN::GPDB::Database`。账号和数据库常在同一实例上配套初始化，但二者不是必须同栈创建。
- 只需要划分实例内计算资源、隔离负载或设置配额时，改用[在既有实例上创建资源组](knowledge://clouds/aliyun/products/gpdb/resource-group-management.md)，不要为了资源组而引入账号或数据库。

## 依赖与创建顺序

- 两个资源都必填 `Properties.DBInstanceId`，并应指向同一个已有实例。实例 ID 可由调用方参数或同模板中能返回实例 ID 的资源提供；实例详情可调用 `DescribeDBInstances` 查询。
- `ALIYUN::GPDB::Database` 的 `Owner` 必填，取值为数据库属主账号名，不是账号资源的逻辑 ID：
  - 属主是同栈新建账号时，`Owner` 引用该账号资源的 `AccountName` 输出。这个引用同时表达取值和创建顺序，ROS 会先创建账号再创建数据库，不依赖资源在模板中的排列顺序：

    ```json
    "Owner": {"Fn::GetAtt": ["<账号逻辑ID>", "AccountName"]}
    ```

  - 属主是已存在账号时，`Owner` 使用调用方传入的账号名；数据库与同模板新建账号资源之间没有必然顺序。
  - 属性之间没有引用关系但业务确实要求先后执行时，才为数据库声明对账号的显式依赖；不要为无关联资源添加依赖。
- 两个资源的字段都直接位于各自 `Properties` 下，没有官方摘要显示的嵌套列表。不要按 API 或 SDK 参数名推断 ROS 层级。

## 账号配置

依据 [`ALIYUN::GPDB::Account` 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-gpdb-account#concept-768399e)，必填 `AccountName`、`AccountPassword`、`DBInstanceId`。

- `AccountName` 官方模式为 `^(?!root$)(?!gp)[a-z][a-z0-9_]{0,14}[a-z0-9]$`：小写字母开头，可含小写字母、数字和下划线，以小写字母或数字结尾，长度 2–16，且不能为 `root` 或以 `gp` 开头。
- `AccountPassword` 官方模式为 `^(?=.*[a-zA-Z])(?=.*[a-z0-9])(?=.*[a-z!@#$%^&*()_+=-])(?=.*[A-Z0-9])(?=.*[A-Z!@#$%^&*()_+=-])(?=.*[0-9!@#$%^&*()_+=-])[a-zA-Z0-9!@#$%^&*()_+=-]{8,32}$|^$`。业务取值须为 8–32 位，且至少包含大写字母、小写字母、数字、特殊字符四类中的三类；特殊字符限于 `!@#$%^&*()_+=-`。模式中的空字符串分支不改变该字段必填的事实。
- `AccountType` 可选，官方取值为 `Super` / `Normal`，默认 `Super`。只有需要普通账号时才写 `Normal`，不要为了复述默认值而添加字段。
- `AccountDescription` 可选，仅在需要描述时写入。密码不应写入描述或作为资源输出暴露；通过模板参数传入时建议设置 `NoEcho: true`。

## 数据库配置

依据 [`ALIYUN::GPDB::Database` 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-gpdb-database)，必填 `DBInstanceId`、`DatabaseName`、`Owner`。

- `Owner` 是数据库属主账号名。同栈新建账号时引用其 `AccountName` 返回值；已有账号时使用调用方提供的账号名。官方摘要未说明 `Owner` 对账号类型的限制，未确认前不要自行收紧或放宽。
- `CharacterSetName` 可选，默认 `UTF8`。仅当业务需要其他字符集时显式写入；官方摘要未给出完整枚举，不能把常见示例当作校验白名单。
- `Collate` 可选，控制字符串比较和排序的区域设置；`Ctype` 可选，控制字符分类和大小写转换规则。二者会改变文本行为，取值兼容性需查询官方资源定义或数据库文档。
- `Description` 可选，仅用于说明用途。

## 可引用返回值与易错边界

- `ALIYUN::GPDB::Account` 的 `Fn::GetAtt` 输出为 `AccountName`、`DBInstanceId`。`AccountPassword`、`AccountType`、`AccountDescription` 是输入属性，不在输出列表中，不能作为取属性目标。
- `ALIYUN::GPDB::Database` 的输出为 `AccessPrivilege`、`CharacterSetName`、`Collate`、`ConnLimit`、`Ctype`、`DBInstanceId`、`DatabaseName`、`Description`、`Owner`、`Size`、`TableSpace`。其中 `AccessPrivilege`、`ConnLimit`、`Size`、`TableSpace` 只出现在输出中；共有属性能否引用仍以该输出列表为准。
- 缺少 `Owner`，或 `Owner` 指向尚未创建成功的账号，会导致数据库创建失败。账号名为 `root`、以 `gp` 开头、长度或字符不合规，或密码复杂度不足，都会被官方模式拒绝。
- `DatabaseName` 命名规则、`Owner` 细化限制、字符集与区域设置完整取值范围在官方摘要中未覆盖；使用前查询 [`ALIYUN::GPDB::Database` 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-gpdb-database)，无法确认时保留未确认状态。

## 官方来源

- [`ALIYUN::GPDB::Account` 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-gpdb-account#concept-768399e)
- [`ALIYUN::GPDB::Database` 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-gpdb-database)
- [AnalyticDB 产品概览](https://help.aliyun.com/zh/analyticdb/)
- [GPDB 产品入口](knowledge://clouds/aliyun/products/gpdb/gpdb.md)
