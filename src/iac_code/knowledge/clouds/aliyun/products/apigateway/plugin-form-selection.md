# 核验插件绑定的适用网关形态

返回[API 网关产品入口](knowledge://clouds/aliyun/products/apigateway/apigateway.md)。

本页回答一个选型问题：为云原生 API 网关或 AI 网关规划插件治理、准备随 ROS 用 `ALIYUN::ApiGateway::PluginAttachment` 把插件绑定到 API 时，这个类型是否适用、要先核实什么。绑定输入、环境取值、发布前置、改绑与输出边界见[绑定插件到 API](knowledge://clouds/aliyun/products/apigateway/bind-plugin.md)，本页不重复。何时读本页：目标网关形态未定，或要判断云原生/AI 网关能否使用本绑定；调用方已固定本类型、只需字段与引用落地时，入口与绑定专题的适用性结论已够用，按该结论执行并如实标注未核实即可。

## 产品总览的分工不是资源适用范围

- 官方产品正文说明 API 网关是 Higress 的企业版，分为云原生 API 网关与 AI 网关：前者深度整合 API 管理、流量网关与微服务网关能力，后者面向 AI 场景统一代理大模型 API 与 MCP Server（[产品指南](https://help.aliyun.com/zh/api-gateway/)）。这是两类产品的定位分工，不是任何 ROS 类型的适用范围声明。
- 官方资源正文对本类型只说明「将插件绑定到 API」，作用粒度是「一个 API＋一个插件＋一个环境」，并要求绑定或解绑前 API 处于发布状态，另给出复用既有 API 与插件、同栈新建 API 和插件两类示例；正文未出现产品形态限定，也未说明是否受传统版退市影响（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-apigateway-pluginattachment)）。三项必填输入、环境枚举与改绑边界见[绑定插件到 API](knowledge://clouds/aliyun/products/apigateway/bind-plugin.md)。
- 两个方向都不能推断：既不能由「产品分云原生与 AI 两类」得出本绑定对两类均适用，也不能反过来断言它一定不支持某类形态。适用性属官方未证实事项，按下列路径核实后再下结论。

## 选型前逐项核验

1. **目标网关形态**：先确认目标网关属于哪条产品线——原 API 网关（专享/Serverless 实例）、云原生 API 网关还是 AI 网关。判定锚点是实例规格前缀与文档所属产品线，见[选择网关产品形态与专享实例](knowledge://clouds/aliyun/products/apigateway/instance-form-selection.md)；`DATASOURCE::ApiGateway::Instance` 只查询原 API 网关实例，不能用它的查询结果证明云原生或 AI 网关的归属。
2. **插件与 API 的归属**：确认 `PluginId` 与 `ApiId` 指向目标形态下同一套业务对象（同一网关、同一产品体系），不是从另一形态或另一资源照搬的编号。官方正文未说明编号的跨形态校验或自动纠正，归属须自行核对，不能假设云端会修正错配。按官方两类场景分别核验：复用既有 API 与插件时，两个编号都来自栈外，本资源没有归属类输出，只能在提交前经目标网关的控制台或官方查询入口核对；同栈新建 API 和插件时，归属由模板内对创建资源合法输出的引用确定（引用写法见[绑定插件到 API](knowledge://clouds/aliyun/products/apigateway/bind-plugin.md)），但仍须确认这些创建资源本身属于目标形态。归属一致同样不证明形态适用。
3. **官方适用说明（与字段问题分开查）**：适用性是产品文档问题，不是 schema 问题。先在目标形态自己的产品文档中核对插件与治理能力及其绑定方式（[云原生 API 网关概述](https://help.aliyun.com/zh/api-gateway/cloud-native-api-gateway/product-overview/what-is-cloud-native-api-gateway)、[AI 网关概述](https://help.aliyun.com/zh/api-gateway/ai-gateway/product-overview/what-is-an-ai-gateway)），再回看[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-apigateway-pluginattachment)是否补充适用形态与前提；两处都未覆盖时经工单确认，不反复重跑同一次查询等结论变化。属性、枚举与返回值等字段级疑问才按[核验模板字段与引用](knowledge://clouds/aliyun/products/apigateway/schema-verification.md)的本地→官方→`GetResourceType` 顺序查阅。
4. **结论口径**：以上任一项未核实，只给出「适用性待核实」的结论并列出核验入口，不承诺该形态可绑定，也不承诺插件生效，更不改用其他 `ApiGateway` 类型或 `APIG` 类型顶替未证实的能力。调用方已明确要求交付本类型时，按其约束写出模板，同时如实标注适用性未核实，不把模板合法当作适用性证据。回答选型时把产品总览的云原生/AI 分工、资源正文的单 API/单插件/单环境与发布前置、适用性未证实及已核验项分开表述，不合并成「均适用」。

## 易错边界

- **把总览分工当适用范围**：产品分云原生与 AI 两类，不等于同一 ROS 绑定类型在两类上都可用。选错形态的代价是能力缺口而非字段报错：JSON 可解析、参数与引用自洽都不构成适用性证据。
- **套用其他资源的形态结论**：`ALIYUN::ApiGateway::Instance` 与 `DATASOURCE::ApiGateway::Instance` 属于原 API 网关体系，那是实例资源的归属结论；资源正文未对插件绑定作同样说明，不能据此断言本类型只适用或同样适用于某形态。流控绑定、签名绑定的输入、前置与输出结论同样不能平移，差异见[绑定插件到 API](knowledge://clouds/aliyun/products/apigateway/bind-plugin.md)。
- **把发布前置当形态证明**：「API 须已发布」是绑定动作的云端前置，与该类型适用于哪类网关是两件事；满足发布前置不证明形态适用，形态适用也不豁免发布前置。
- **把退市时间线当适用性判断**：停止新购与停服时间线约束的是原 API 网关实例（见[选择网关产品形态与专享实例](knowledge://clouds/aliyun/products/apigateway/instance-form-selection.md)），官方未说明本绑定类型是否随之受限，不要据此推断云原生或 AI 形态可用或不可用。
- **把栈成功或输出回显当适用性证据**：资源创建成功、输出回显 `ApiId`/`PluginId`，只说明按输入提交了绑定配置；本资源输出不含网关形态、归属或绑定状态信息（输出集见[绑定插件到 API](knowledge://clouds/aliyun/products/apigateway/bind-plugin.md)），因此既不证明目标形态适用，也不证明两个编号归属正确；输出里没有形态信息同样不是「不支持」的证据。
- **把 schema 查询当适用性证据**：`GetResourceType` 与官方 schema 只回答必填项、枚举与返回值，不声明产品形态适用范围；查得到字段不等于该形态可用，重复查询也不会把「未证实」变成「已支持」。适用性以官方适用说明（目标形态产品文档、官方资源文档）或工单结论为准。

本页只界定适用性的证据边界与核验路径，不宣称任何形态已验证可绑定，也不宣称库存、权限、部署或运行时健康已验证。
