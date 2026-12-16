# 内容安全 Aligreen

内容安全（Aligreen，产品线现为 [AI 安全护栏](https://help.aliyun.com/zh/product/28415.html)）面向 AI 应用与 UGC 内容提供合规审核与防护，覆盖图、文、音、视频与文档等多模态内容，提供内容审核、提示词攻击、敏感数据、模型幻觉、AI 鉴别等检测能力。用 ROS 编排本产品时，常见的是审核业务场景与审核结果回调两类配置。

## 资源选型与依赖

- `ALIYUN::Aligreen::BizType`：创建内容审核业务场景，让审核策略按业务场景区分，可导入行业模板或已有场景配置（[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-aligreen-biztype)）。需要按业务场景区分审核策略时才创建；复用、新建、导入行业模板与沿用已有场景配置的选择见[创建与导入审核业务场景](knowledge://clouds/aliyun/products/aligreen/biztype-scenario.md)。
- `ALIYUN::Aligreen::Callback`：配置审核结果回调，把机器审核或自助审核的结论推送到业务服务 URL（[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-aligreen-callback)）。需要主动推送并由业务系统处置时才创建；业务侧只同步调用审核接口取结果的，无需本资源。首次接入且接收端需要验签时，先确认接收端已实现的算法，再在创建时显式选择 `CryptType`；通知范围、回调地址、算法映射与省略属性边界见[配置审核结果回调](knowledge://clouds/aliyun/products/aligreen/callback-notification.md)。
- 官方属性定义未提供两类资源之间的绑定字段，也没有属性级强制依赖；两者可同栈并列声明，也可拆分到不同栈。只有外部明确要求表达创建顺序时，才使用 ROS 通用 `DependsOn`，不要为“绑定场景与回调”虚构字段。
- 两类资源的命名规则、列表枚举、长度上限、可写属性与 `Fn::GetAtt` 输出集合相互独立，不能互相套用。只处理 Callback 时不必读取业务场景专题；只处理 BizType 时不必读取回调专题。

## 查询与操作边界

1. 先确定资源类型与业务目标，再读取对应专题；避免为单个资源问题遍历全部产品页。
2. 字段名、类型、必填、枚举、长度、更新能力与输出集合，以对应官方 ROS 资源 schema 为第一依据。
3. 需要确认当前环境实际可用的资源、属性或输出时，再用 ROS `GetResourceType` 查询；摘录不完整、资料冲突或页面不可达时，先补查 schema 与 `GetResourceType`，不要改用宽泛搜索或推断缺失细节。
4. 回调地址可达性、回调送达与验签结果属于部署后联调；模板通过语法检查不能等同于链路可用。
