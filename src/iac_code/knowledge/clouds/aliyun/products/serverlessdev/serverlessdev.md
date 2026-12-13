# Serverless 开发平台（ServerlessDev）

Serverless 开发平台以「项目」为单位组织 Serverless 应用的开发与部署。ROS 资源 `ALIYUN::ServerlessDev::Project` 用于创建一个项目：既可以只创建项目本体、后续在平台上再安排部署，也可以在创建时附带模板配置，由平台自动创建默认环境并完成部署。该资源可独立声明，[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-serverlessdev-project)未要求配套其他 ROS 资源类型；需要与其他云服务配套时，先经官方文档确认关联方式，不要凭 API/SDK 参数推断 ROS 依赖关系。

## 核心选型

- **仅创建项目**：填写必填 `Name`，省略 `Spec.TemplateConfig`，不触发自动部署。命名规划、复用已有项目的判断与最小声明见[创建项目与命名规划](knowledge://clouds/aliyun/products/serverlessdev/create-project.md)。
- **创建即部署**：非空 `Spec.TemplateConfig` 会自动创建默认环境并完成自动部署，它是触发实际部署动作的开关，不是静态备注；其中 `TemplateName` 必填。取舍与填写细节见[创建即部署与部署角色选择](knowledge://clouds/aliyun/products/serverlessdev/auto-deploy.md)。
- **部署角色用默认还是自定义**：省略 `Spec.RoleArn` 时平台扮演主账号下的默认角色 `aliyundevsdefaultrole`；需要收敛部署权限时指定自定义的最小权限 RAM 角色。角色选择与权限边界见[创建即部署与部署角色选择](knowledge://clouds/aliyun/products/serverlessdev/auto-deploy.md)。
- **按环境决定是否创建**：用 `Conditions` 配合 `Fn::Equals` 控制资源创建，引用该资源的输出必须挂同一条件。写法见[输出项目信息与按条件创建](knowledge://clouds/aliyun/products/serverlessdev/outputs-and-conditions.md)。
- **按条件创建叠加创建即部署**：`Condition` 只决定项目是否创建，不是部署开关；条件成立且 `Spec.TemplateConfig` 非空时，仍会创建默认环境并自动部署。多环境拆分设计与故障定位见[按条件创建时的自动部署排查](knowledge://clouds/aliyun/products/serverlessdev/conditional-create-auto-deploy.md)。

## 关键约束

- `Name`（string，必填）需唯一且创建后不可变更，格式受 `AllowedPattern` 约束（总长 2–64 个字符，首字符为英文字母）；命名要在创建前一次定稿，完整正则与易错边界见[创建项目与命名规划](knowledge://clouds/aliyun/products/serverlessdev/create-project.md)。
- `Description`（string）、`Labels`（map）、`Spec`（map）均可选，仅在需要时补充。`Name`、`Description`、`Labels` 官方标注不允许更新；`Spec` 部署配置的更新标记在顶层与子属性间不一致，变更存量项目前先按[创建即部署与部署角色选择](knowledge://clouds/aliyun/products/serverlessdev/auto-deploy.md)核对。
- 已核实的输出属性仅 `Fn::GetAtt` 的 `Name`（项目名称）；官方页未说明 `Ref` 对该资源的返回值，使用前先确认，不要假定它返回项目名。输出写法见[输出项目信息与按条件创建](knowledge://clouds/aliyun/products/serverlessdev/outputs-and-conditions.md)。

## 字段查询与缺口处理

本页与专题未覆盖的字段（如 `Labels` 键值约束、名称唯一性的作用范围、`Ref` 返回值、既有项目的复用/导入方式、`Spec` 的实际更新行为），以 ROS `GetResourceType`（`ResourceType=ALIYUN::ServerlessDev::Project`）实时返回或[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-serverlessdev-project)为准，确认后再写入模板，不得凭猜测补写。在线元数据临时不可用不代表该资源或字段不受支持，可回退到已核实的离线知识继续构建，并如实注明未确认项。

离线核对只能确认模板结构与字段格式；名称是否可用、角色权限是否充足、部署能否成功，由服务端在创建与部署时校验。
