# 云数据传输 CDT（Cloud Data Transfer）ROS 资源参考

云数据传输 CDT 是对云上网络带宽统一计费的产品：把分散在多款云产品的公网流量与专线私网流量统一汇总、统一出账，提供免费额度、按量计费与公网流量累计阶梯计费（每月按地域累计，用量越大单价越低），解决多产品流量用量与费用分散、购买和运维对账不便的问题（[什么是云数据传输CDT](https://help.aliyun.com/zh/cdt/product-overview/what-is-cdt)）。开通 CDT 本身免费，但 ECS 等实例不会自动启用 CDT 计费，须手动升级。

ROS 中对应资源为 `ALIYUN::CDT::ResourcePackage`，用于在模板中购买 CDT 资源包，抵扣经 CDT 出账的公网流量费用。

## 核心选型结论

- **先升级，再购买**：仅在控制台手动升级至 CDT 计费后，存量与新增的按流量计费实例才经 CDT 统一出账；未升级前仍按原产品计费出账，此时购买资源包的适用性须先核实。按带宽计费实例升级后仍在原产品统计费用与出账，资源包不抵扣这部分费用。
- **先核免费额度再决定购买**：开通 CDT 即获每月公网流量免费额度，分中国内地/非中国内地两档；月流量低于对应地域额度时通常无需购买。额度数值、生效时间与分地域容量评估见专题。
- **地域匹配**：`Region` 区域组须与待抵扣流量的产生地域匹配；`north-america`/`south-america` 的官方中文标注疑似互换，核实前不采信任一方。
- **开通后不可关闭**：要停止产生 CDT 费用，须停用或释放相关云产品的按流量计费资源，而非关闭 CDT 服务本身。
- 购买前决策清单、容量评估思路与判断示例见专题：[购买 CDT 资源包：适用条件与容量决策](knowledge://clouds/aliyun/products/cdt/resource-package-purchase.md)。

## ALIYUN::CDT::ResourcePackage（CDT 资源包）

用途：创建 CDT 资源包，创建成功后可输出订单与资源包实例标识。属性约束与输出依据 [ROS 资源官方文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cdt-resourcepackage)：

- **新购而非复用**：该类型是新购下单。账号中已有可用资源包时，不要在业务栈中重复声明，否则会重复购买；官方 schema 未提供导入或引用已有资源包的属性。何时把资源包纳入栈管理的取舍见上述专题。
- **依赖**：官方 schema 未列出对其他 ROS 资源类型的依赖，可在模板中独立声明；属性均扁平位于 `Resources.<逻辑ID>.Properties` 下，没有嵌套配置对象，不得凭 API/SDK 参数名推断 ROS 层级。产品级前提是先手动升级至 CDT 计费（见上方选型结论与专题）。
- **必填属性**（须同时提供，可由调用方参数经 `Ref` 传入）：
  - `Capacity`：integer，资源包容量，单位 GB，取值 50–102400；经 `Number` 参数传入时须为范围内整数，字符串、非整数或越界取值不合法。
  - `Pack`：string，套餐信息；官方未给出固定枚举，取值从询价 `getPrice` 请求 payload 的 `components` 字段获取，不得凭记忆或字段名填写。`components` 是询价 API 载荷字段，不是本资源的 ROS 属性。
  - `Region`：string，区域组枚举：`chinese-mainland`、`asia-pacific`、`europe`、`north-america`、`south-america`、`middleeast`、`finance-cloud`。它是区域组，不是 `cn-hangzhou` 之类的常规地域 ID；`cn-*` 形式取值不在 AllowedValues 内，直接填入会校验失败。
- **可选属性**：`ISP`（string，运营商），官方摘要未记录取值约束与启用条件，仅在用户明确要求且取值经官方核实后填写，不主动补齐。
- **买定不可改**：上述四个属性官方均标注不允许更新；容量、套餐与区域组要一次定妥，改配置需重新购买。`Pack`、`Region` 经 `String` 参数传入时类型须匹配；资源属性自身的范围与枚举约束不因参数未重复声明而放宽。
- **输出引用**（`Fn::GetAtt`）：仅 `InstanceId`（CDT 资源包 ID）与 `OrderId`（订单 ID）——标识资源包本身取 `InstanceId`，跟踪本次购买订单取 `OrderId`，不得使用文档未列出的属性名。最短写法：`{"Fn::GetAtt": ["<资源逻辑ID>", "OrderId"]}`，第一个元素须为本模板中已声明的资源逻辑 ID。
- 资源与输出可各自声明 `Condition` 实现条件创建与条件输出（ROS 通用编排能力，不是 CDT 产品限制）；条件名须已在 `Conditions` 中定义，引用条件创建资源的输出须声明同一 `Condition`。
- 购买不等于立即抵扣：适用条件、地域标注核对、免费额度下的容量决策与购买后核对见专题 [购买 CDT 资源包：适用条件与容量决策](knowledge://clouds/aliyun/products/cdt/resource-package-purchase.md)。

## 导航

- 产品知识与专题导航：[index.md](knowledge://clouds/aliyun/products/index.md)
- ROS 原生模板最佳实践：[ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)
- 模板参数规范（AssociationProperty、Label、分组）：[template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)

## 资料查询入口

- 属性、约束与输出的完整定义：[ALIYUN::CDT::ResourcePackage](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cdt-resourcepackage)，或 ROS `GetResourceType`（`ResourceType=ALIYUN::CDT::ResourcePackage`）。
- 计费升级、免费额度与关闭限制：[什么是云数据传输CDT](https://help.aliyun.com/zh/cdt/product-overview/what-is-cdt)；产品文档入口：[云数据传输](https://help.aliyun.com/zh/cdt/)。
- 官方摘录未覆盖的套餐取值、抵扣范围与顺序、资源包有效期与退订规则，购买前经官方购买页、询价或计费文档核实，不在本页推断。
