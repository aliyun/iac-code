# 为产品组合配置启动约束

在阿里云 ROS 模板中使用 `ALIYUN::ServiceCatalog::Constraint`，为指定产品组合中的产品设置启动约束时，采用本专题。资源文档将 `ConstraintType` 固定为 `Launch`，用于把产品在该组合中的启动操作绑定到指定 RAM 角色；本页覆盖该资源的模板编写与排查判断。

## 何时采用

- 最终用户自身权限不足以执行产品模板，需要以统一 RAM 角色启动产品，或需要按产品组合集中管理启动身份。
- 产品、产品组合、产品与组合的关联关系以及 RAM 角色已经存在；本资源不创建、不修改这些对象。
- 需要发布或更换模板内容时，不使用本资源，改用[创建并发布服务目录产品版本](knowledge://clouds/aliyun/products/servicecatalog/create-product-version.md)。

## 依赖与前置条件

- `PortfolioId` 与 `ProductId` 均必填，共同定位约束对象；两者须指向已存在且相互关联的产品组合和产品。约束按“产品组合 + 产品”成对生效，跨产品组合前逐个确认目标对象，不能默认一个约束覆盖所有组合。
- 复用已有对象时，产品 ID 与产品组合 ID 由调用方作为参数传入；若对象由同一 ROS 栈内其他资源创建，引用其可用 ID 输出并按需要声明依赖，不在模板中固化猜测值。
- `Config.LocalRoleName` 指向的 RAM 角色必须已存在，并被授予所选产品版本模板实际所需的权限。本资源不创建角色，也不修改角色授权；权限不足应在角色侧补齐。
- 复用集中角色便于统一治理，独立角色便于按组合或产品最小化授权；不要用宽泛权限角色规避逐项授权。
- 约束与产品版本没有直接属性依赖。发布新版本后通常无需重建约束，但应复核新模板是否引入原角色不具备的操作。

## 配置判断

- `ConstraintType` 必填，官方定义固定为 `Launch`；即使经参数传入，取值也须保持 `Launch`。
- `Config` 必填，为 map。启动约束的官方格式为 `{"LocalRoleName": "<role_name>"}`；`LocalRoleName` 是 `Properties.Config` 内的嵌套键，不是 `Properties` 的直接子属性。按官方格式填写角色名，使用角色 ID 前先核对目标含义。
- `Description` 可选，长度为 1–128 个字符；仅在能帮助识别约束用途时填写。
- 产品、产品组合、RAM 角色的创建，以及产品与组合的关联和授权，不在本资源覆盖范围内；完成后再把对象标识传入模板。

## 输出与易错边界

- `Fn::GetAtt` 合法输出为 `ConstraintId`，可作为约束标识回传；它不是产品 ID、产品组合 ID 或产品版本 ID。引用规则见 [ros/ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)。
- 最常见的层级错误是把 `LocalRoleName` 直接写到资源 `Properties` 下；它必须嵌套在 `Config` map 内。
- 常见配置错误还包括：把 `ConstraintType` 写成其他取值、把 `PortfolioId` 与 `ProductId` 指向不相关对象，或未核对角色名含义就直接填入角色 ID。
- 创建约束不代表已验证角色权限。启动失败时先检查前置 ID、组合内关联、角色权限与所选产品版本，再检查模板语法。
- 按条件创建资源或输出属于 ROS 通用能力，见 [ros/ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)。
- 未覆盖字段或格式不确定时，查询[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-servicecatalog-constraint)或 ROS `GetResourceType` 返回的 schema。

## 官方来源

- `ALIYUN::ServiceCatalog::Constraint` 资源 schema：https://help.aliyun.com/zh/ros/developer-reference/aliyun-servicecatalog-constraint
