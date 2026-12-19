# 新建后端签名

返回[API 网关产品入口](knowledge://clouds/aliyun/products/apigateway/apigateway.md)。

`ALIYUN::ApiGateway::Signature` 用于在 ROS 栈中创建后端签名，由栈新建并管理一组签名名称与 Key/Secret（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-apigateway-signature)）。

## 何时采用

- **需要由栈新建并管理后端签名**：用本类型，`SignatureName`、`SignatureKey`、`SignatureSecret` 三项必填，缺一项即不满足资源定义。是否创建、输出是否生效可由 `Condition` 控制；三项必填仍按资源定义核对，写法见[ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)。
- **已建好密钥，要让指定环境的 API 使用它**：绑定由 `ALIYUN::ApiGateway::SignatureBinding` 处理，见[绑定后端签名到 API](knowledge://clouds/aliyun/products/apigateway/bind-backend-signature-to-api.md)；本类型只创建密钥。
- **只是读取已有实例信息或排查 ACL**：用 `DATASOURCE::ApiGateway::Instance` 只读查询（见[查询已有网关实例](knowledge://clouds/aliyun/products/apigateway/query-instance.md)、[排查已有实例的访问控制](knowledge://clouds/aliyun/products/apigateway/acl-troubleshooting.md)）；数据源不创建、不修改资源，也不返回签名，把只读查询当成签名创建会漏建签名。
- **需要新的网关入口、规格或计费单元**：那是 `ALIYUN::ApiGateway::Instance` 的职责（见[新建网关实例](knowledge://clouds/aliyun/products/apigateway/create-instance.md)）；实例资源不创建后端签名，两者的输入属性与返回值互不通用。
- **想复用或接管栈外已有签名**：官方资料只说明本类型创建后端签名，未说明接管、导入已有签名的方式；不推断「新建即接管」，须另查[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-apigateway-signature)与[产品指南](https://help.aliyun.com/zh/api-gateway/)。

## 三项必填输入的合法性

[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-apigateway-signature)的属性表只有这三项，均为 String、均必填，没有条件必填分支；返回值也只有 `SignatureId`。三项分别承载名称、Key、Secret，语义不同，默认各自绑定对应输入，不能互相替代，也不要为凑齐字段追加实例、分组或 API 绑定属性。

- `SignatureName`（签名名称）：长度 4~50 个字符，以英文或中文字符开头，可包含英文字符、中文字符、数字和下划线（_）。
- `SignatureKey`（签名 Key 值）：长度 6~20 个字符，以英文字符开头，可包含英文字符、数字和下划线（_）。
- `SignatureSecret`（签名 Secret 值）：长度 6~30 个字符，以英文字符开头，可包含英文字符、数字、下划线（_）及特殊字符 `@`、`#`、`!`、`*`。

输入绑定排查：

- **约束各不相同，输入不能混用**：名称可中文开头并含中文，Key/Secret 必须英文开头；长度上限分别为 50、20、30，下限分别为 4、6、6；`@#!*` 只出现在 Secret 的允许字符集，名称与 Key 不含这些符号。若复用同一取值，须先确认它同时满足三项约束，不能因某一项合法就推定其余项合法。
- **不要搬用其他资源的输入**：实例名称 `InstanceName` 的长度与字符集是另一套约束（见[新建网关实例](knowledge://clouds/aliyun/products/apigateway/create-instance.md)），实例规格、可用区与数据源的 `InstanceId` 都不是签名属性值；启停开关用 `Condition` 表达，不写入签名业务属性。
- **属性范围**：不要凭 API/SDK 参数记忆追加实例、分组或 API 绑定属性；需要三项之外的属性时，先查官方完整定义或 ROS `GetResourceType`，不据记忆推断 ROS 属性层级。
- **参数承载**：三项属性对应的输入参数类型随所承载属性（均为 String）。官方属性表的「必须」列只约束资源 `Properties`，不等同于参数定义里的必填键；上文长度、首字符与字符集是资源属性的合法边界，也不自动成为参数级校验键。参数命名与可用键由 ROS 参数规范决定，产品侧不额外规定，写法见[ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)与[官方参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)。Key/Secret 为敏感凭据，公开示例与知识库不写真实值；官方示例取值已脱敏，须按实际情况替换，完整语法与 YAML/JSON 示例见[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-apigateway-signature)。

## 更新边界：名称创建前定妥，Key/Secret 可随栈更新

[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-apigateway-signature)的「允许更新」列标注：

- `SignatureName` **不允许更新**：名称是创建期决策，创建前按真实意图定妥，不要指望栈更新原地改名。
- `SignatureKey`、`SignatureSecret` **允许更新**：可经栈更新轮换，新值仍须满足上文长度、首字符与字符集约束；允许更新不等于放松创建期合法性核对，也不构成对下游验签结果的承诺。

「不允许更新」只是官方标注，不说明修改名称时栈更新会拒绝、替换重建还是报错，也不说明云端已有签名会发生什么；提交以改名为目的的栈更新前先核实 ROS 更新行为，核实顺序与实例侧同类判断一致，见[迁移网关实例配置](knowledge://clouds/aliyun/products/apigateway/migrate-instance.md)。不据此推断「改名会新建签名」或「可接管已有签名」。

## 返回值与下游引用

官方返回值只有 `SignatureId`（后端签名 ID），经 `Fn::GetAtt` 取，最短写法 `{"Fn::GetAtt": ["<签名逻辑ID>", "SignatureId"]}`（`<...>` 为占位符，按实际逻辑 ID 替换）。

- 栈输出与下游引用取签名资源自身的 `SignatureId` 返回值，不用输入参数替代；`Ref` 的返回语义官方资料未说明，不默认其等于 `SignatureId`，需要时先核实。
- 输出属性归属不同：`SignatureId` 属于 `ALIYUN::ApiGateway::Signature`；实例资源的 `InstanceId`、`Arn` 与数据源的 `AclId` 等分属各自类型的合法输出集（归属对比见[查询已有网关实例](knowledge://clouds/aliyun/products/apigateway/query-instance.md)），`Fn::GetAtt` 取错资源类型的字段会失败。
- **创建成功不等于绑定或验签生效**：返回签名 ID 只说明签名已创建，不说明已绑定到任何 API/分组，也不说明后端验签通过；由栈建立绑定须另声明 `ALIYUN::ApiGateway::SignatureBinding`（见[绑定后端签名到 API](knowledge://clouds/aliyun/products/apigateway/bind-backend-signature-to-api.md)），验签结果须以实际请求验证并查[产品指南](https://help.aliyun.com/zh/api-gateway/)。

## 易错边界

- 把只读实例查询当成签名创建，或把名称当成可随栈更新的字段。
- 三项输入混用、未经验证共用一个值、漏写任一项，或把官方脱敏示例值当真实输入。
- 用输入参数代替 `SignatureId` 返回值，或向实例资源/数据源取签名字段。
- 从创建成功推断已有签名被接管、签名已绑定或验签已通过。

## 须另查官方资料的部分

- 已有签名的接管/导入、轮换 Key/Secret 后验签是否生效：官方摘录未说明，不推断；签名与 API/分组的绑定由 `ALIYUN::ApiGateway::SignatureBinding` 处理，见[绑定后端签名到 API](knowledge://clouds/aliyun/products/apigateway/bind-backend-signature-to-api.md)，其余查[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-apigateway-signature)与[产品指南](https://help.aliyun.com/zh/api-gateway/)。
- 签名与实例/分组的归属关系、配额与运行时行为不在本页推断。
