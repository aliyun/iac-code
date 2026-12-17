# 排查 VPC 授权配置

返回[API 网关产品入口](knowledge://clouds/aliyun/products/apigateway/apigateway.md)。

`ALIYUN::ApiGateway::VpcAccessConfig` 用于配置 VPC 授权，以便专有网络的 API 对外提供服务：把专有网络内的一个后端实例及其端口登记为一条自定义命名的授权，网关据此访问该后端（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-apigateway-vpcaccessconfig)）。用 ROS 交付 API 网关、需要让网关访问专有网络内的 ECS 或 SLB 后端时，由栈新建或配置该授权，不能只查询。本页覆盖选用条件、依赖、四项必填输入与常见配置错误的排查顺序；完整语法与 YAML/JSON 示例见官方资源文档，本页不复制整份属性表。

## 何时采用：先分清四种职责

- **配置 VPC 授权（本类型）**：登记「哪个后端实例、哪个端口、属于哪个专有网络、授权叫什么名字」。授权对象是后端实例的专有网络访问，不是网关实例本身。
- **创建网关入口**：`ALIYUN::ApiGateway::Instance` 创建并管理专享网关实例，负责入口、规格与计费（见[新建网关实例](knowledge://clouds/aliyun/products/apigateway/create-instance.md)）；实例建成不代表任何 VPC 授权已存在。
- **新建后端签名**：`ALIYUN::ApiGateway::Signature` 管理后端验签的 Key/Secret（见[新建后端签名](knowledge://clouds/aliyun/products/apigateway/create-backend-signature.md)）；签名与网络授权是两件事，互不替代。
- **只读查询实例与 ACL**：`DATASOURCE::ApiGateway::Instance` 只查询、不创建不修改（见[查询已有网关实例](knowledge://clouds/aliyun/products/apigateway/query-instance.md)）；`AclStatus`、`AclId` 只说明访问控制是否开启、关联了哪条策略（见[排查已有实例的访问控制](knowledge://clouds/aliyun/products/apigateway/acl-troubleshooting.md)），既不说明 VPC 授权是否存在，也不能替代授权配置。

反过来，本类型不创建网关实例、不创建 VPC/ECS/SLB，也不配置签名或 ACL；四者的输入属性与返回值互不通用。

## 依赖与前置条件

- 授权指向的专有网络与后端实例须先存在，本类型不创建它们；后端类型与网络归属按下文排查顺序第 2、3 步核对。
- **栈外已有网络与后端**：`VpcId`、`InstanceId` 由调用方参数传入，模板内无资源依赖，适合复用现有环境。
- **同栈创建网络与后端**：两项取对应资源的返回属性（属性名以各自资源定义为准，不凭记忆写），形成先建网络/后端、后配授权的隐式依赖。
- 本资源无返回属性，下游不能从它读取网络或后端信息（见「更新与引用边界」）。

## 四项必填输入与影响选型的约束

[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-apigateway-vpcaccessconfig)属性表中「必须」为是的顶层属性只有以下四项，缺一项即不满足资源定义；四项均标注允许更新：

- `InstanceId`（String）：后端 ECS 或 SLB 的实例 ID，**必须属于 `VpcId` 所指定的专有网络**。填的是后端实例，不是网关实例——实例资源返回、数据源查到的 `InstanceId` 是网关实例 ID，两者对象不同，不能混填。官方属性表约束为 ECS/SLB，`GetResourceType` 属性摘要的英文描述另列 ALB/NLB，两处口径不一致；后端确为 ECS/SLB 时按属性表判断，不必为此另查元数据，其他后端类型先按官方资源定义核实（见文末），不据此放宽。
- `Name`（String）：自定义授权名称，官方约束**需要保持唯一**，创建或更新前核对唯一性，不要给多条授权复用同一名称。它不是实例名称 `InstanceName`、签名名称 `SignatureName` 或策略名称 `AclName`；本资源未给出长度与字符集约束，不要套用其他资源的命名限制。唯一性范围与重名行为摘录未说明，存疑时查官方文档。
- `Port`（Integer）：后端实例对应的端口号，整数。`GetResourceType` 属性摘要给出范围 1~65535，中文属性表「约束」列为无（[资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-apigateway-vpcaccessconfig#concept-61489-zh)）；取值校验按该官方 schema 范围写，不把常见端口示例当完整枚举。承载参数用 `Number`，不用 `String` 承载端口。
- `VpcId`（String）：后端所属专有网络 ID，须与后端实例实际所属网络一致。

返回值：官方明确 `Fn::GetAtt` **无**（[返回值说明](https://help.aliyun.com/zh/ros/developer-reference/aliyun-apigateway-vpcaccessconfig#concept-61489-zh)），详见下文「更新与引用边界」。

## 配置排查顺序

授权声明报错、授权建不出来或配置与预期不符时，按以下顺序逐项定位，修正依据即上节官方约束，不要跳步。取证分工：资源类型、四项必填输入、参数类型、更新与输出按本页已列官方约束核对即可，不必为确认这些另查元数据；未覆盖或与实际报错冲突时再查官方资源文档或 ROS `GetResourceType`，元数据临时不可用时以官方资源文档属性表为准并标注待核实，不把临时失败当作类型或属性不受支持；后端类型与实际网络归属经 ECS/SLB 官方渠道核实，授权重名经 API 网关官方渠道核实。`DATASOURCE::ApiGateway::Instance` 只查网关实例，不能代替后端或授权查询。

1. **必填是否齐全、键名是否对**：逐字核对 `Properties` 下的 `InstanceId`、`Name`、`Port`、`VpcId`，缺项按资源定义补齐，不用空串、占位值或另一属性的输入凑数；不要自造 `VpcAccessName`、`BackendPort` 之类键名，也不要按 API/SDK 参数记忆追加实例、分组或 API 绑定属性。确需四项之外的属性先查官方完整定义或 ROS `GetResourceType`。
2. **后端类型是否对**：`InstanceId` 是否为后端 ECS/SLB 实例 ID。常见错填：网关实例 ID（实例资源返回值或数据源查到的网关实例）、签名 ID、ACL 策略 ID、资源逻辑 ID、环境/交付开关取值。排除后改绑真正的后端实例输入。
3. **网络归属是否一致**：`InstanceId` 与 `VpcId` 是一组绑定输入，不能各自取自不同环境。核对后端实例实际所属 VPC 与 `VpcId` 是否同一个，同账号不等于同 VPC，归属须经官方渠道（ECS/SLB 控制台或查询接口）核实。数据源输出的 `UserVpcId`、`VpcOwnerId` 描述的是网关实例侧网络归属，不等于后端所在专有网络，不要直接搬用。不属于同一网络时，以后端实际所属网络改 `VpcId`，或改选该网络内的后端实例；跨账号、跨网络能否授权官方摘录未说明，先核实。
4. **授权名称是否唯一**：创建或更新前经官方渠道核对已有授权名称，冲突时换一个未被占用的名称，不要假定重名会覆盖既有授权，也不要把环境/交付开关或实例名当作授权名称。
5. **端口类型是否为整数**：`Port` 是否为整数、承载参数是否为 `Number`；字符串端口、小数、端口列表或端口范围都按误配修正为整数端口，取值范围以上节官方定义为准。

## 输入语义与启用边界

- 四项语义不同，分别承载后端实例、授权名称、端口与专有网络（`<...>` 为占位符；完整语法与示例见官方资源文档）：

```json
"Properties": {
  "InstanceId": { "Ref": "<后端ECS或SLB实例ID参数>" },
  "Name": { "Ref": "<授权名称参数>" },
  "Port": { "Ref": "<Number端口参数>" },
  "VpcId": { "Ref": "<专有网络ID参数>" }
}
```

- **误绑怎么改**：`Name` 等业务属性不得绑到环境/交付开关，也不能取实例、签名、数据源等其他资源的输入。改绑到调用方已为该属性声明的业务参数（草稿常见按「资源逻辑 ID + 属性原名」派生命名，如 `<逻辑ID>Name`）；参数名由调用方决定、产品侧不规定，找不到对应参数先核实，不新造参数名、不改写开关参数本身，其余参数与字段原样保留。
- 承载参数类型随所承载属性（各项类型见上节）：整数端口用 `Number`，字符串属性用 `String`，不从其他参数复制类型；遇到未解析或占位的参数类型，按它承载的属性补齐。资源属性表的「必须」只约束资源 `Properties`，不等同于参数定义里的必填键；参数写法见[ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)。
- 是否创建授权、输出是否生效由 `Condition` 表达，资源与输出各自挂条件：复用草稿已声明的条件名，按启用意图选语义为「启用」的那条，不要挂到相反分支，也不新造条件名或改写开关取值；未被引用的既有条件与参数原样保留。条件函数写法见[ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)。

## 更新与引用边界

- **四项均允许更新**：后端实例、名称、端口与专有网络可经栈更新改写，不必按「创建期一次定妥」处理；实例创建必填项（顶层仅 `Tags` 可更新，见[迁移网关实例配置](knowledge://clouds/aliyun/products/apigateway/migrate-instance.md)）与签名 `SignatureName`（见[新建后端签名](knowledge://clouds/aliyun/products/apigateway/create-backend-signature.md)）的不允许更新边界不适用于本资源。
- **「允许更新」不等于效果已验证**：改 `InstanceId`、`VpcId`、`Port` 会改变授权指向的后端；官方标注不说明更新后云端授权如何变化、旧授权是否保留、生效时点或请求是否连通。变更后经官方渠道回读实际授权状态，并以实际请求验证，不假设栈更新成功即后端可达。
- **无 `Fn::GetAtt` 返回值**：`InstanceId`、`Name`、`VpcId` 是输入属性，不是输出，向本资源 `Fn::GetAtt` 取这些字段会失败。要引用本资源就写 `{"Ref": "<授权逻辑ID>"}`，不要写 `{"Fn::GetAtt": ["<授权逻辑ID>", "InstanceId"]}` 这类表达式，也不要用输入参数替代对资源自身的引用；`Ref` 的具体返回语义官方摘录未说明，不推断它等于某个属性值。需要网关实例 ID、ACL 等字段时向各自资源类型取，归属对比见[查询已有网关实例](knowledge://clouds/aliyun/products/apigateway/query-instance.md)。
- **逻辑 ID 由调用方指定，不是类型短名**：`VpcAccessConfig` 是类型标识，不能拿来当资源逻辑 ID。本资源没有属性输出，逻辑 ID 是下游唯一能引用的把手；改写既有声明时保留调用方指定的逻辑 ID、四项输入绑定与下游 `Ref` 目标。用类型短名替换后 JSON 仍合法、四项必填也仍齐全，解析与必填核对都查不出来，却同时改错了派生参数名与输出引用目标。
- **授权创建成功不等于链路已通**：不说明 API/分组已绑定该授权，也不说明后端已可被访问；API 发布、安全组、监听、路由、后端服务健康与网络放通须另经官方渠道确认。

## 须另查官方资料的部分

- ALB/NLB 等 ECS/SLB 之外的后端类型（中文属性表与 `GetResourceType` 英文描述口径不一致）、`Name` 唯一性范围与重名行为、`Ref` 返回语义：查[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-apigateway-vpcaccessconfig)或 ROS `GetResourceType`，不据摘录推断完整约束。
- 授权与 API/分组的绑定方式、跨账号授权、更新或删除授权对在途请求的影响、运行时连通根因（安全组、监听、路由）：官方摘录未说明，查[产品指南](https://help.aliyun.com/zh/api-gateway/)与运行时诊断，并以实际请求验证。
- 完整语法与 YAML/JSON 示例见官方资源文档，示例取值已脱敏，须按实际情况替换。
