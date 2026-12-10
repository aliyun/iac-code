# 在已有实例上初始化账号与数据库

本专题覆盖 `ALIYUN::GPDB::Account` 与 `ALIYUN::GPDB::Database` 的字段约束、依赖顺序和易错边界；产品用途与核心选型见主入口[云原生数据仓库 AnalyticDB PostgreSQL 版（GPDB）](knowledge://clouds/aliyun/products/gpdb/gpdb.md)。

## 何时采用

- 实例已存在，需要在实例内开通可连接的访问账号和业务数据库：用 Account 建账号、Database 建库并指定属主。两类资源都不创建实例，也不负责实例规格、网络与白名单；这些前提没就绪时先解决实例侧问题。
- 复用已有资源：账号或数据库已由控制台或历史堆栈建好时，直接把已有名称作为参数传入，不必用 ROS 重复声明；只建数据库时仅声明 Database，`Owner` 传入已有账号名。
- 层级事实：两类资源的属性均直接位于各自 `Properties` 下，没有嵌套配置对象或列表项；不要按字段名或 API/SDK 参数名推断 ROS 层级。

## 依赖与创建顺序

- 共同依赖：两类资源的 `DBInstanceId` 都必填且指向已存在的实例；同一实例上初始化账号和数据库时引用同一个实例 ID。实例详情可调用 `DescribeDBInstances` 查询（Account 资源文档注明）。
- `Owner` 必填，取值是数据库属主账号名，因此属主账号必须先于数据库存在。按取值来源分三种情况：
  - 复用已有账号：`Owner` 由参数传入已有账号名，数据库与同栈账号资源之间没有直接依赖，仅共同依赖实例，无强制先后顺序。
  - 同栈新建账号：`Owner` 写为对账号资源 `AccountName` 输出的 `Fn::GetAtt` 引用，由引用表达式形成隐式依赖，ROS 先创建账号再创建数据库；不要仅依赖资源在模板中的声明顺序。
  - 两资源属性间没有引用关系但仍需控制先后顺序时，用 `DependsOn` 显式声明数据库依赖账号。
- 缺少必填 `Owner`，或 `Owner` 指向尚未创建的账号，是创建失败的常见原因。

最短局部片段（占位符示意 `Owner` 的隐式依赖写法，非完整模板）：

```json
"<数据库逻辑ID>": {
  "Type": "ALIYUN::GPDB::Database",
  "Properties": {
    "DBInstanceId": {"Ref": "<实例ID参数>"},
    "DatabaseName": {"Ref": "<数据库名参数>"},
    "Owner": {"Fn::GetAtt": ["<账号逻辑ID>", "AccountName"]}
  }
}
```

## 账号命名与密码约束

`ALIYUN::GPDB::Account` 的属性均为 string，必填 `AccountName`、`AccountPassword`、`DBInstanceId`，可选 `AccountDescription`、`AccountType`（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-gpdb-account#concept-768399e)）：

- `AccountName`：仅小写字母、数字、下划线（`_`）；以小写字母开头，以小写字母或数字结尾；长度 2–16；不能为 `root`，不能以 `gp` 开头。
- `AccountPassword`：长度 8–32；至少包含大写字母、小写字母、数字、特殊字符四类中的三类；特殊字符仅限 `!@#$%^&*()_+=-`。
- `AccountType`：官方 AllowedValues 仅 `Super` / `Normal`（默认 `Super` 创建高权限账号）；`Normal` 创建普通账号，需要普通账号或调用方明确指定时再显式设置。
- `AccountDescription`：账号描述，仅需描述时写入。
- 可引用输出（`Fn::GetAtt`）仅 `AccountName`、`DBInstanceId`；`AccountPassword`、`AccountType`、`AccountDescription` 是输入属性，不在输出列表中，不能作为 `Fn::GetAtt` 目标。

官方 AllowedPattern（逐字，可用于离线校验）：

- `AccountName`：`^(?!root$)(?!gp)[a-z][a-z0-9_]{0,14}[a-z0-9]$`
- `AccountPassword`：`^(?=.*[a-zA-Z])(?=.*[a-z0-9])(?=.*[a-z!@#$%^&*()_+=-])(?=.*[A-Z0-9])(?=.*[A-Z!@#$%^&*()_+=-])(?=.*[0-9!@#$%^&*()_+=-])[a-zA-Z0-9!@#$%^&*()_+=-]{8,32}$|^$`。模式末尾的 `|^$` 分支允许空串通过正则，但该属性必填，取值仍须由调用方显式提供，不能据此交空密码。

## 数据库属主、字符集与区域设置

`ALIYUN::GPDB::Database` 的属性均为 string，必填 `DBInstanceId`、`DatabaseName`、`Owner`，可选 `CharacterSetName`、`Collate`、`Ctype`、`Description`（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-gpdb-database)）：

- `Owner`：数据库属主账号名，取值来源与顺序控制见上文「依赖与创建顺序」。
- `Collate` 决定字符串比较与排序规则，`Ctype` 决定字符分类与大小写转换规则，二者是独立的区域设置参数。官方摘要未给出取值枚举、默认值与两者的联动约束，按目标实例支持的语言环境查询官方文档后再取值，不要凭常识填 `zh_CN`、`en_US` 之类的值当作已验证结论。
- 调用方明确指定的取值即使等于服务默认值也应显式写入对应属性；需要默认行为时不必主动补齐可选属性。
- `DatabaseName` 的命名规则（不得套用账号名规则）与 `Owner` 的细化取值约束（如是否限定账号类型）官方摘要未覆盖，需要时查询官方 schema（ROS `GetResourceType`）或上述资源文档页确认，未确认的细节不得写成事实。
- 可引用输出（`Fn::GetAtt`）：`AccessPrivilege`、`CharacterSetName`、`Collate`、`ConnLimit`、`Ctype`、`DBInstanceId`、`DatabaseName`、`Description`、`Owner`、`Size`、`TableSpace`。输出列表与 Properties 不是同一集合：`AccessPrivilege`、`ConnLimit`、`Size`、`TableSpace` 只出现在输出中，不是可填写的属性；可引用性以输出列表为准，不要按属性名推断，把输出列表当作可写属性集合（或反之）会写出不存在的属性或非法引用。

本页只支撑模板编写与离线核对，不代表云端库存、权限、部署结果或运行时健康已验证；实际结果以 ROS 堆栈事件和实例侧查询为准。
