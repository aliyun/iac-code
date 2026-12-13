# 信任策略、权限与取值约束

返回主入口：[访问控制 RAM](knowledge://clouds/aliyun/products/ram/ram.md)。本页给出新建角色时的信任策略与权限结构、取值约束与引用边界。结构依据 [ALIYUN::RAM::Role 官方定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ram-role)，查询依据 [DATASOURCE::RAM::Role 官方定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-ram-role)。

## 何时采用

- 新建供可信实体扮演的角色，需要写信任策略与权限。
- 需要把角色信息传给其他资源，或在同栈创建后引用该角色的输出。

## 信任策略 AssumeRolePolicyDocument

官方结构：

- `AssumeRolePolicyDocument`：`Version`（String，必填）、`Statement`（List，必填）。
- `Statement` 项：`Effect`（String，取值 `Allow`/`Deny`）、`Action`（String）、`Principal`（Map）、`Condition`（Map）。`Action` 官方类型是 String 而非列表，多操作的写法按 RAM 信任策略语法核对，不要按字段名推断成数组。
- `Principal`：`RAM`（List，阿里云账号）、`Service`（List，阿里云服务）、`Federated`（List，身份提供商）。
- 官方子表把 `Statement` 各项与 `Principal` 三类主体都标为“非必填”，这只说明 schema 不强制；实际填写时按场景给出对应主体与操作，否则信任策略无法表达预期的可扮演者。
- `Version` 的具体取值未在官方摘录中给出，按官方文档填写，不臆造版本号。

各键的取值格式（主体写法、`Action` 命名、`Condition` 键）在官方摘录中未展开，填写前按 Role 官方文档与 RAM 信任策略语法核对，不凭记忆补写。

更新边界的一个易误读点：官方信任策略子表把 `Version`、`Statement` 及其子键的“允许更新”列标为“否”，而父属性 `AssumeRolePolicyDocument` 标为“是”。能否原地修改信任策略以父属性的更新边界为准（见[既有角色的纳管、配置变更与删除保护](knowledge://clouds/aliyun/products/ram/role-change-and-protection.md)）；子表该列的含义摘录未说明，存疑时用 ROS `GetResourceType` 核对 schema，不据此断言某个子键不可修改。

参数元信息见 [ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)；RAM 专用 `AssociationProperty` 取值未在离线资料中核实，无法确认时省略该字段并按参数规范页指引查证，不臆造取值。

## 权限：内联与挂载

- `Policies`（List）：内联权限策略，描述允许对哪些资源执行哪些操作；列表项嵌套键在摘录中仅露出 `Description` 便被截断，其余子键使用前查官方 `Policies` 属性定义。
- `PolicyAttachments`（Map）：按名称挂载系统与自定义策略，依赖目标策略已存在（账号内已有或同栈先创建），名称需与实际策略名一致；内部键结构查官方 `PolicyAttachments` 属性定义。

## 取值约束

- `RoleName`：必填，1~64 个字符，可包含英文字母、数字、半角句号（.）与短划线（-）；另受自定义约束 `ram.role.name` 校验，具体规则以官方 schema 为准。
- `Description`：最长 1024 个字符。
- `MaxSessionDuration`：3600~43200 秒，默认 3600 秒。调用方明确指定会话时长时，即使等于默认值也显式写入；未被要求时不补写默认值，也不改动既有取值。
- `Tags`：创建时最多 20 项，每项 `Key` 必填、`Value` 可选，完整路径 `Properties.Tags[].Key`、`Properties.Tags[].Value`。
- 以上为官方摘录给出的约束；未列出的属性、嵌套键与默认值查官方资源定义，不据摘录推断完整约束。

## 属性参数化与绑定

- 每个外部输入用独立参数经 `Ref` 绑定到对应属性：`RoleName` 用 `String` 参数，`AssumeRolePolicyDocument` 用 `Json` 参数并开启 `NoEcho: true`。逐项核对绑定目标，不得把某个属性的输入误绑到另一属性或另一资源。
- 调用方限定“仅使用要求的字段”新建参数时，参数定义只保留被要求的字段（如 `Type`、`NoEcho`、调用方指定的 `AllowedValues` 或元信息）；未要求的 `Description`、`Label`、长度约束等不擅自添加。这条精简规则只适用于新建参数：更新既有模板时，原参数定义连同元数据整体保留，改绑属性引用也不删除原参数，见[既有角色的纳管、配置变更与删除保护](knowledge://clouds/aliyun/products/ram/role-change-and-protection.md)的最小改动规则。
- 输出读取资源实际返回的属性（`Fn::GetAtt`，如 `RoleId`），不用输入参数替代资源返回值。

## 引用与依赖边界

- `ALIYUN::RAM::Role` 的 `Ref` 返回值未在离线来源中给出，需要时核对官方 schema，不凭推断使用；输出集合与 `Fn::GetAtt` 跨类型限制见主入口对应资源说明。
- 同栈创建后查询的依赖写法（隐式 `Fn::GetAtt` 引用或 `DependsOn`）见[主入口](knowledge://clouds/aliyun/products/ram/ram.md)的 `DATASOURCE::RAM::Role` 说明；查询不存在的角色会失败。
- 栈更新时是否刷新数据源由 `RefreshOptions` 决定，复用既有角色时的命名冲突与删除保护，均见[既有角色的纳管、配置变更与删除保护](knowledge://clouds/aliyun/products/ram/role-change-and-protection.md)。
