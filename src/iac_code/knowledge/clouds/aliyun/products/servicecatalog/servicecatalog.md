# 服务目录 ServiceCatalog 产品入口

服务目录 ServiceCatalog 将经过治理的 ROS 或 Terraform 模板发布为产品版本，并通过产品组合向最终用户提供受控的自助部署入口。管理员通常预先创建产品、产品组合和 RAM 角色；在 ROS 模板中用 `ALIYUN::ServiceCatalog::ProductVersion` 为已有产品发布版本，用 `ALIYUN::ServiceCatalog::Constraint` 为产品指定启动身份。本入口只覆盖这两个 ROS 资源的选型、关键前置与排查边界，不覆盖产品、产品组合、RAM 角色或其他 ServiceCatalog 资源的创建。

## 核心选型

- **发布版本与多版本演进**：产品已经存在，需要把一版 ROS 或 Terraform 模板接入为可部署版本，或模板内容迭代后发布新版本并逐步完成新旧切换时，使用 `ALIYUN::ServiceCatalog::ProductVersion`。只调整启动身份时不使用它。模板内容迭代不能靠修改旧版本换入新模板，须在同一产品下新建版本；旧版本用允许原地更新的 `Guidance` 与 `Active` 标记状态，避免最终用户继续选用即将停用的旧版本。新建与原地更新、输入与输出细节见[创建并发布服务目录产品版本](knowledge://clouds/aliyun/products/servicecatalog/create-product-version.md)。
- **设置启动身份**：产品已进入目标产品组合，需要让最终用户以指定 RAM 角色启动产品时，使用 `ALIYUN::ServiceCatalog::Constraint`。发布或更换模板内容时不使用它。仅更换启动角色或修改约束描述时，对既有约束做最小差异的原地更新；更换产品组合或产品时先用更改集核对新建、替换及 `ConstraintId` 引用的影响，ROS 默认不自动替换。可修改范围、保留规则与逐项差异核对见[为产品组合配置启动约束](knowledge://clouds/aliyun/products/servicecatalog/configure-launch-constraint.md)。
- **前置对象缺失**：产品、产品组合或 RAM 角色尚不存在时，先通过服务目录控制台、API 或对应资源完成创建并取得标识；本页两个资源都不承担这些创建动作。

## 关键约束与操作判断

- 两类资源都只作用于既有对象：`Constraint` 的 `ProductId` 与 `PortfolioId` 须指向已存在且相互关联的产品与产品组合；`ProductVersion` 的 `ProductId` 须指向已存在的产品。
- 复用已有资源还是同栈创建：产品、产品组合与 RAM 角色通常预先创建后作为输入引用；只有前置对象由同一模板内其他资源产出时，才引用其逻辑 ID 或可用 ID 输出，必要时用 `DependsOn` 声明创建顺序。
- 发布版本前核对 `TemplateType` 与 `TemplateUrl` 所指模板的实际类型一致，并确认 URL 来自受信任来源且不携带凭证；配置启动约束前确认 RAM 角色具备所选版本模板实际所需的权限。
- 两类资源没有直接属性依赖。同栈使用时通常共享同一 `ProductId`，但版本内容、角色权限与组合内授权仍需分别确认。按条件创建资源或输出属于 ROS 通用能力，见 [ros/ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)。
- 模板语法校验、schema 查询与运行前置条件是不同问题；校验或查询通过不代表产品、组合关联、角色权限或模板 URL 已满足。失败排查先核对前置 ID、角色权限与模板来源。
- 字段、取值或语义疑问先按资源分流：`ProductVersion` 的新建与原地更新边界、`Guidance` 与 `Active` 状态组合先读[创建并发布服务目录产品版本](knowledge://clouds/aliyun/products/servicecatalog/create-product-version.md)；`Constraint` 的启动身份、可更新字段与替换影响先读[为产品组合配置启动约束](knowledge://clouds/aliyun/products/servicecatalog/configure-launch-constraint.md)。专题未覆盖的字段再查询文末官方资源文档或 ROS `GetResourceType` 返回的 schema。

## 共享 Wiki 专题

- 产品知识索引与专题导航：[products/index.md](knowledge://clouds/aliyun/products/index.md)
- ROS 模板结构、内置函数与条件部署：[ros/ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)
- 参数与条件定义、`AssociationProperty` / `Label` 规范：[ros/template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)
- `TemplateType` 为 `RosTerraformTemplate` 时的 Terraform 模板规范与 ROS 集成：[ros/terraform-template.md](knowledge://clouds/aliyun/products/ros/terraform-template.md)

## 官方来源

- `ALIYUN::ServiceCatalog::ProductVersion`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-servicecatalog-productversion
- `ALIYUN::ServiceCatalog::Constraint`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-servicecatalog-constraint

未覆盖字段、完整枚举语义与版本差异以官方资源文档为准。
