# Serverless 开发平台（ServerlessDev）

Serverless 开发平台以「项目」为单位组织 Serverless 应用的开发与部署。ROS 资源 `ALIYUN::ServerlessDev::Project` 用于创建一个项目：既可以只创建项目本体、后续在平台上再安排部署，也可以在创建时附带模板配置，由平台自动创建默认环境并完成部署。该资源可独立声明，[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-serverlessdev-project)未要求配套其他 ROS 资源类型；需要与其他云服务配套时，先经官方文档确认关联方式，不要凭 API/SDK 参数推断 ROS 依赖关系。

## 核心选型

- **仅创建项目**：只填写唯一必填属性 `Name`，省略 `Spec.TemplateConfig`，不触发自动部署。命名规划、复用已有项目的判断与最小声明见[创建项目与命名规划](knowledge://clouds/aliyun/products/serverlessdev/create-project.md)。
- **创建即部署与部署角色**：非空 `Spec.TemplateConfig` 会自动创建默认环境并完成自动部署，它是触发部署动作的开关而非静态备注，其中 `TemplateName` 必填；省略 `Spec.RoleArn` 时平台扮演主账号默认角色 `aliyundevsdefaultrole`，需要收敛权限则指定自定义最小权限 RAM 角色。取舍与填写细节见[创建即部署与部署角色选择](knowledge://clouds/aliyun/products/serverlessdev/auto-deploy.md)。
- **按环境决定是否创建**：用 `Conditions` 配合 `Fn::Equals` 控制资源创建，引用该资源的输出必须挂同一条件。写法见[输出项目信息与按条件创建](knowledge://clouds/aliyun/products/serverlessdev/outputs-and-conditions.md)。
- **按条件创建叠加创建即部署**：`Condition` 只决定项目是否创建，不是部署开关；条件成立且 `Spec.TemplateConfig` 非空时，仍会创建默认环境并自动部署。多环境拆分设计与故障定位见[按条件创建时的自动部署排查](knowledge://clouds/aliyun/products/serverlessdev/conditional-create-auto-deploy.md)。

## 按决策先后直查

本页已链接该产品全部专题，无需再用 grep 或目录扫描找页。先定资源选择：项目创建、默认环境与部署都由 `ALIYUN::ServerlessDev::Project` 这一种创建型资源承担（不是只读查询），官方资料未提供独立的「环境」或「部署」ROS 资源类型，不要寻找或虚构这类声明。调用方已给出组件与资源类型的映射时，资源集合以该映射为准；业务场景词只是背景描述，不指向其他产品的 ROS 资源，不要为未声明的组件搜索其他产品页面或运行目录。再按下表选中一行，按该行顺序读，命中即停：一个场景通常只需一到两页，不要为入口已核实的事实逐页通读专题或在线复核。

| 需求形态 | 直查位置与顺序 |
| --- | --- |
| 只建项目、不带条件、输出项目名称 | 本页「关键约束」已给出唯一必填属性与可用输出；用参数承接外部输入时读[创建项目与命名规划](knowledge://clouds/aliyun/products/serverlessdev/create-project.md)「最小声明与参数绑定」（必填参数=不写 `Default`，不加 `Required` 等未点名字段），命名与复用判断见同页「命名约束」「复用已有项目还是同栈新建」 |
| 修复或补全模板草稿（资源类型待补全、业务属性引用绑错对象、资源与输出条件不一致） | 顺序固定，两页读完即可交付：① 资源类型与资源集合 → 本页开头；② 属性绑定与参数类型、逻辑 ID 一致性 → [创建项目与命名规划](knowledge://clouds/aliyun/products/serverlessdev/create-project.md)「最小声明与参数绑定」；③ 条件与输出对齐 → [输出项目信息与按条件创建](knowledge://clouds/aliyun/products/serverlessdev/outputs-and-conditions.md)「按条件创建项目」「可用的输出写法」。不涉及意外部署时不必读排查专题 |
| 创建即部署，或选择部署角色 | [创建即部署与部署角色选择](knowledge://clouds/aliyun/products/serverlessdev/auto-deploy.md)：「只建项目还是创建即部署」→「TemplateConfig 的条件必填与依赖」→（按需）「部署角色：默认还是自定义」 |
| 写条件创建或条件化输出的语法 | [输出项目信息与按条件创建](knowledge://clouds/aliyun/products/serverlessdev/outputs-and-conditions.md)：「可用的输出写法」→「按条件创建项目」 |
| 条件成立却发生意外部署，或按环境混合两种模式 | [按条件创建时的自动部署排查](knowledge://clouds/aliyun/products/serverlessdev/conditional-create-auto-deploy.md)「按决策先后直查」：前置（资源选择）→ ① 条件实际结果与本次生效的声明 → ② 模板配置是否非空、`TemplateName` 是否填写 → ③ 输出是否挂同一条件。判据与判别表就写在各步内，单页读完即可定位 |
| 自动部署失败，或部署时间与创建时间对不上 | [按条件创建时的自动部署排查](knowledge://clouds/aliyun/products/serverlessdev/conditional-create-auto-deploy.md)「按决策先后直查」的 ④（区分触发与失败）；角色权限 → [创建即部署与部署角色选择](knowledge://clouds/aliyun/products/serverlessdev/auto-deploy.md)「部署角色：默认还是自定义」 |

## 关键约束

- `Name`（string）是[官方属性表](https://help.aliyun.com/zh/ros/developer-reference/aliyun-serverlessdev-project)中唯一的必填属性，最小声明只需它；名称需唯一、创建后不可变更，格式受 `AllowedPattern` 约束，命名要在创建前一次定稿（完整正则与易错边界见[创建项目与命名规划](knowledge://clouds/aliyun/products/serverlessdev/create-project.md)）。
- `Description`（string）、`Labels`（map）、`Spec`（map）均可选。`Name`、`Description`、`Labels` 官方标注不允许更新；`Spec` 的更新标记在顶层与子属性间不一致，变更存量项目前先按[创建即部署与部署角色选择](knowledge://clouds/aliyun/products/serverlessdev/auto-deploy.md)核对。
- 已核实的输出属性仅 `Fn::GetAtt` 的 `Name`（项目名称）；官方页未说明 `Ref` 对该资源的返回值，不要假定它返回项目名。带条件的输出写法见[输出项目信息与按条件创建](knowledge://clouds/aliyun/products/serverlessdev/outputs-and-conditions.md)。

## 字段缺口与核实边界

[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-serverlessdev-project)的顶层属性只有 `Name`、`Description`、`Labels`、`Spec`，除 `Name` 外均可选，`Spec` 内也只有可选的 `RoleArn` 与 `TemplateConfig`；「只建项目」的必填项据此已完整核实，不需要再抓取官方页确认是否另有必填属性。本页与专题未覆盖的字段（如 `Labels` 键值约束、名称唯一性的作用范围、`Ref` 返回值、既有项目的复用/导入方式、`Spec` 的实际更新行为），以 ROS `GetResourceType`（`ResourceType=ALIYUN::ServerlessDev::Project`）实时返回或官方资源定义为准，确认后再写入模板，不得凭猜测补写。在线元数据临时不可用（如域名解析失败）不代表该资源或字段不受支持：一次抓取失败即回退到已核实的离线知识继续构建，并如实注明未确认项，不要反复重试同一地址。

离线核对只能确认模板结构与字段格式；名称是否可用、角色权限是否充足、部署能否成功，由服务端在创建与部署时校验。
