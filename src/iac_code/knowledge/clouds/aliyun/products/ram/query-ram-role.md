# 查询并复用已有 RAM 角色

本专题面向 `DATASOURCE::RAM::Role` 的查询、复用与同栈依赖决策，说明何时采用、依赖什么以及容易踩什么坑。

## 何时采用

- 角色已存在，且模板只需要读取属性或把 `RoleId`、`Arn`、`RoleName` 交给下游资源/输出时，使用 `DATASOURCE::RAM::Role`。它是只读查询，不创建、不修改角色。
- 查询指定角色时显式提供 `RoleName`。官方定义说明未指定时使用当前 RAM 角色；不要因为该属性可选而误以为查询任意目标（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-ram-role)）。
- 目标角色不存在时，数据源不能补建缺失角色；应先创建，或改用账号中已有角色。创建与配置判断见 [创建 RAM 角色并配置授权](knowledge://clouds/aliyun/products/ram/create-ram-role.md)。
- 同栈创建后只需要 `Arn`、`RoleId`、`RoleName` 时，直接对 `ALIYUN::RAM::Role` 使用 `Fn::GetAtt`，无需再声明数据源；需要 `CreateDate`、`Description`、`MaxSessionDuration`、`UpdateDate` 时使用数据源。

## 复用与同栈创建

- 复用已有角色：模板不负责角色生命周期时，数据源 `RoleName` 直接指向既有角色名称，只表达读取关系。
- 同栈创建后查询：模板负责创建角色并需要后续引用时，先创建 `ALIYUN::RAM::Role`，再让数据源查询同一角色。角色资源可输出 `RoleName`，数据源用 `RoleName` 选择目标（[角色资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ram-role#concept-48369-zh)、[数据源资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-ram-role)）。可将数据源 `RoleName` 引用角色输出形成隐式依赖：

```json
"RoleName": {"Fn::GetAtt": ["<角色逻辑ID>", "RoleName"]}
```

- 也可用 `DependsOn` 显式声明“先角色、后数据源”。两种方式都应指向同一个角色资源；不要仅凭名称相似推断依赖关系。
- 不确定角色是否已存在时，不要用查询结果替代创建决策；先核对账号中的角色，或查看角色资源的存在性行为。`IgnoreExisting` 的默认值与完整语义以 [官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ram-role#concept-48369-zh)为准。

## 刷新与输出选择

- `RefreshOptions` 只影响栈更新时的数据源刷新，不是角色筛选条件。官方摘要列出 `Always` 与 `Never` 常见取值，并说明 `Never` 表示栈更新时从不刷新该数据源；`Always` 的具体行为与默认值未在摘录中展开，采用前核对 [官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-ram-role)。
- `DATASOURCE::RAM::Role` 可取 `Arn`、`CreateDate`、`Description`、`MaxSessionDuration`、`RoleId`、`RoleName`、`UpdateDate`（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-ram-role)）。需要角色标识取 `RoleId`，跨账号或跨服务授权取 `Arn`，继续按名称查询取 `RoleName`；描述、会话时长和创建/更新时间按对应字段取值。
- `ALIYUN::RAM::Role` 仅可取 `Arn`、`RoleId`、`RoleName`（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ram-role#concept-48369-zh)）。数据源多出的 `CreateDate`、`Description`、`MaxSessionDuration`、`UpdateDate` 不能套用到创建资源。

## 易错边界

- 期望数据源自动创建或修复角色：数据源不会创建角色，目标缺失时查询失败。
- 未指定 `RoleName` 却以为在查询指定目标；默认语义是当前 RAM 角色。
- 同栈查询缺少依赖，导致查询先于角色创建执行。
- 在创建资源上取 `CreateDate`、`UpdateDate` 等仅数据源支持的输出。
- 把 `RefreshOptions` 当作筛选条件，或在未核对默认行为时依赖刷新策略。

## 官方资料

- [`DATASOURCE::RAM::Role` 资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-ram-role)
- [`ALIYUN::RAM::Role` 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ram-role#concept-48369-zh)
- [访问控制 RAM 产品文档](https://help.aliyun.com/zh/ram/)
