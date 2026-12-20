# 配置 VPC 授权让专有网络 API 对外服务

返回[API 网关产品入口](knowledge://clouds/aliyun/products/apigateway/apigateway.md)。

`ALIYUN::ApiGateway::VpcAccessConfig` 用于配置 VPC 授权，以便专有网络的 API 对外提供服务（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-apigateway-vpcaccessconfig)）。它在 ROS 栈中交付一条授权配置，输入描述指定专有网络及该网络内的后端实例与端口。它不是网关实例、API、分组或绑定关系；配置提交成功至多证明授权已创建或更新，不证明 API 已绑定该授权，也不证明对外服务已生效。

## 何时采用

- **采用**：用户已有指定专有网络内的 ECS 或 SLB 后端实例，准备随 ROS 栈新建或更新 VPC 授权，让专有网络 API 对外服务，且能逐项提供 `InstanceId`、`Name`、`Port`、`VpcId` 四个必填输入。
- **迁移既有授权**：目标是把栈外已有 VPC 授权迁入 ROS 统一管理时，先走[迁移 VPC 授权与既有资源保护](knowledge://clouds/aliyun/products/apigateway/migrate-vpc-access.md)核对身份、管理方式与保护边界；本页处理新建或栈内更新，不把同名声明当作接管。
- **不创建后端**：ECS、SLB 等后端实例由对应产品资源或用户既有资源提供；本资源只登记授权，不代表后端已就绪、可达或健康。
- **不是实例交付或查询**：创建并管理网关实例走[新建网关实例](knowledge://clouds/aliyun/products/apigateway/create-instance.md)，只读查询既有实例走[查询已有网关实例](knowledge://clouds/aliyun/products/apigateway/query-instance.md)；两者都不产生 VPC 授权。
- **不是 API 绑定**：把 VPC 授权应用到 API、发布环境并使其对外可达的流程，官方资源正文未覆盖；本页不据此推断配置提交即绑定或生效。
- 交付前自检：`Type` 写完整类型名且未被条件跳过；后端 `InstanceId` 属于 `VpcId` 所指网络；`Name` 唯一；`Port` 对应该实例端口；输出未使用 `Fn::GetAtt`。

## 四项必填与误配判断

以下为官方资源正文核实的属性（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-apigateway-vpcaccessconfig)）：

- `InstanceId`：String、必填、允许更新，是 ECS 或 SLB 的实例 ID，且必须属于 `VpcId` 所指定的专有网络。常见误配：把网关/专享实例 ID 当作后端 `InstanceId`，或填入不属于该 `VpcId` 的后端——两者都不满足归属条件。
- `Name`：String、必填、允许更新，自定义授权名称，须保持唯一。重复名称不符合唯一性要求；冲突报错与覆盖行为正文未说明，勿推断。
- `Port`：Integer、必填、允许更新，是实例对应的端口号，不是网关监听端口。官方正文约束列为「无」；离线 `GetResourceType` 摘要另见 1~65535 的范围，属摘要口径，最终以官方资源文档与实际校验为准。
- `VpcId`：String、必填、允许更新，专有网络 ID；后端归属以它为准，不要用交换机 ID 或其他网络标识替代。

后端类型口径需注意：官方正文写「ECS 或 SLB 的实例 ID」；离线 `GetResourceType` 摘要的英文描述另写 ECS/SLB/ALB/NLB。两处不一致，正文未确认前不要把 ALB/NLB 当作已证实支持；确需使用其他后端类型时先按官方资源文档与 API 网关操作文档核实。

模板生成时，属性集合以目标资源定义为准：官方资源正文的属性表与 `GetResourceType` 摘要都只出现上述四项，不要按名称相近的其他 VPC 类资源补写 `VswitchId` 等字段，也不要把网关实例 ID 或 SLB 监听 ID 写进 `Properties`；确需其他属性时先查官方资源文档。四项均允许更新，但官方未说明更新是原地生效还是触发替换、对既有授权 ID 与下游引用的影响；更新前先核实，勿用「允许更新」推断替换或不变。

## 输出与引用

- `Fn::GetAtt` 无返回值：本资源不能读取任何属性。需要输出时直接引用资源自身逻辑 ID，如 `{"Ref": "<VPC授权逻辑ID>"}`；调用方要求「直接引用资源自身的逻辑 ID、不读取其属性」时即用此写法，不要自行换成 `Fn::GetAtt`，也不要从实例或其他资源代取。
- `InstanceId`、`Name`、`Port`、`VpcId` 是输入属性，不是返回值；资源逻辑 ID 由调用方给定（「A 对应 ApiGateway 产品的 VpcAccessConfig」中的 A），`VpcAccessConfig` 只是类型名段。
- 未单独命名的参数按逻辑 ID 拼接属性原名：`<A>InstanceId`、`<A>Name`、`<A>Port`、`<A>VpcId`；`Port` 为 Integer，对应参数 `Type` 用 `Number`，其余为 `String`。调用方明确给定参数名或取值限制时按其要求执行。

## 排查顺序

出现输入参数、类型或输出问题时先离线核对，再查云端语义：

1. **职责**：模板存在独立的 `ALIYUN::ApiGateway::VpcAccessConfig` 资源；实例、数据源、日志、签名、流控绑定资源都不承担 VPC 授权职责，检查它们不能证明授权已交付。
2. **属性集合**：逐项回读 `Properties`，只保留四项必填；出现输入参数问题时，逐个资源核对调用方的明确绑定、其余参数的命名规则和下游引用，检查是否误用另一资源的输入（如 `VswitchId`、网关实例 ID 或 SLB 监听 ID）。
3. **归属与取值**：`InstanceId` 是 `VpcId` 网络内 ECS/SLB 后端实例 ID；`Name` 唯一；`Port` 对应实例端口且为整数。后端类型若超出正文口径，先核实再采用。
4. **更新**：四项允许更新；替换语义、既有授权复用与下游影响官方未说明，不据「允许更新」推断。
5. **输出**：无 `Fn::GetAtt` 返回值，只能直接 `Ref` 本资源逻辑 ID；出现类型或输出错误时，分别核对创建资源与只读查询各自支持的返回属性。
6. **生效**：授权配置提交成功不等于 API 已绑定该授权或已对外服务；绑定入口、发布环境与实际生效流程须按官方资源文档与[产品指南](https://help.aliyun.com/zh/api-gateway/)核实，不凭创建成功推断。

## 待核实边界

以下未在官方正文覆盖，本页不推断其存在或缺失，使用前经官方渠道核实：本资源适用的产品形态（传统专享实例、云原生 API 网关、AI 网关）及是否要求先有网关实例；复用既有授权或跨栈共享；删除授权对 API 绑定的影响；更新替换语义；绑定到 API、分组或环境的具体流程与生效条件。查询入口为[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-apigateway-vpcaccessconfig)与[产品指南](https://help.aliyun.com/zh/api-gateway/)。

调用方给出逻辑 ID、参数命名或引用写法约束时的通用逐项核对见[核验模板字段与引用](knowledge://clouds/aliyun/products/apigateway/schema-verification.md)。本页是官方正文摘要，不是完整 schema；未列出的字段不代表不存在，追加属性前先查官方资源文档。
